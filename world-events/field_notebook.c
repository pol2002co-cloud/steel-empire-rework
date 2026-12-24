/* Live world index. IDs are re-resolved after each modal; no saved pointers. */
static int field_before(u32 a,u32 b){
    const unsigned char *x=(const unsigned char *)(a+0x14), *y=(const unsigned char *)(b+0x14);
    for(int i=0;i<32;i++){if(x[i]!=y[i])return x[i]<y[i];if(!x[i])break;}
    return V(a+4)<V(b+4);
}

static int field_other_armies(u32 t){
    int count=0;
    for(int i=0;i<15;i++){
        u32 a=V(t+0x50654+i*4);
        if(a&&V(a+8)==t&&V(a)!=1&&V(a+0x1c))count++;
    }
    return count;
}
static int field_orders(int id,int type){
    u32 manager=V(0x48d394),head,node,count;int n=0;
    if(!manager||!(head=V(manager+4))||(count=V(manager+8))>4096)return 0;
    for(node=V(head);node&&node!=head&&count;node=V(node),count--){
        const u32 *q=(const u32 *)(node+8);
        if(q[0]==2&&q[4]==(u32)id&&q[1]==(u32)type)n++;
    }
    return n;
}
static int field_event_goals(int id){
    int count=0;
    if(V(S_BASE)==S_MAGIC)for(int i=0;i<3;i++){
        u32 *c=card(i);
        if(!c||STATUS(c)!=2||ID(c)>=WORLD_EVENT_COUNT)continue;
        int goal=EVENTS[ID(c)].goal;
        if((TRAVELLING(c)||goal==1||goal==4||goal==6)&&c[2]==(u32)id)count++;
    }
    return count;
}

/* At most four ranges per tier plus a Back action in the original dialog. */
static int field_pick_range(u32 parent,const u32 *cities,int count){
    for(;;){
        const char *labels[5];char rows[4][84];
        int block=(count+3)/4,n=(count+block-1)/block;
        for(int i=0;i<n;i++){
            int begin=i*block,end=begin+block<count?begin+block:count;
            const char *first=(const char *)(cities[begin]+0x14);
            if(end==begin+1)labels[i]=first;
            else {FMT(rows[i],"%s ~ %s",first,(const char *)(cities[end-1]+0x14));labels[i]=rows[i];}
        }
        labels[n]="뒤로";int choice=scene_select(parent,ART_ROUTE,labels,n+1);
        if(choice<0||choice>=n)return 0;
        int begin=choice*block,len=count-begin<block?count-begin:block;
        if(len==1)return V(cities[begin]+4);
        int result=field_pick_range(parent,cities+begin,len);
        if(result)return result;
    }
}

static int field_pick_city(u32 parent,int filter){
    u32 cities[100],w=world();int count=0;
    if(!w)return 0;
    for(int i=0;i<100;i++){
        u32 actor=V(w+0x23c+i*4),t=actor?V(actor+0x7c):0;
        if(!t||!V(t+4)||V(t+4)>100||!*(const char *)(t+0x14))continue;
        int id=V(t+4);
        if(filter==FIELD_FRIENDLY&&!occupied(t))continue;
        if(filter==FIELD_AIRPORT&&!facility(t,20))continue;
        if(filter==FIELD_OTHER&&!field_other_armies(t))continue;
        if(filter==FIELD_TRADE&&(!trade_destination(t)||t==ui_town(parent)))continue;
        if(filter==FIELD_CONTRACT&&!field_orders(id,0)&&!field_orders(id,1)&&!field_event_goals(id))continue;
        int j=count;
        while(j&&field_before(t,cities[j-1])){cities[j]=cities[j-1];j--;}
        cities[j]=t;count++;
    }
    if(!count){message(parent,"현재 조건에 맞는 도시가 없습니다.");return 0;}
    return field_pick_range(parent,cities,count);
}

static int field_mercenary_hq(u32 city){
    return city==63||city==65||city==66||city==67||city==69||city==71;
}

static void field_reserve(u32 parent,u32 t){
    u32 head=V(t+0x50a4c),node=head?V(head):0;
    unsigned guard=0;int count=0,used=0;char line[250];
    while(node&&node!=head&&guard++<4096){
        u32 person=V(node+8);node=V(node);
        if(!alive(person))continue;
        const char *name=(const char *)(person+0x18);
        used+=FMT(line+used,"%s%s %s",used?" / ":"",V(person+8)==3?"영웅":"용병",*name?name:"이름 없음");
        if(++count%4==0){
            scene_say(parent,ART_GARRISON,(const char *)(t+0x14),line);used=0;
            if(node&&node!=head){const char *more[]={"다음 대원","닫기"};if(scene_select(parent,ART_GARRISON,more,2)!=0)return;}
        }
    }
    if(used)scene_say(parent,ART_GARRISON,(const char *)(t+0x14),line);
    if(!count)message(parent,"도시 대기 명단이 비어 있습니다.");
}
static void field_people(u32 parent,u32 t){
    /* 15 garrisons, 81 member slots per army. Do not retain pointers between dialogs. */
    int cursor=0;
    while(cursor<15*81){
        char line[250]; int used=0,n=0;
        while(cursor<15*81 && n<4){
            int at=cursor++;
            u32 a=V(t+0x50654+(at/81)*4);
            if(!a||V(a+8)!=t)continue;
            u32 person=V(a+0x60+(at%81)*4);
            if(!alive(person))continue;
            const char *name=(const char *)(person+0x18);
            used+=FMT(line+used,"%s%d군 %s",n?" / ":"",V(a+0x14),*name?name:"일반 용병");
            n++;
        }
        if(n)scene_say(parent,ART_GARRISON,(const char *)(t+0x14),line);
        if(cursor==15*81){if(!n)message(parent,"주둔 대원 명단이 끝났습니다.");return;}
        const char *actions[]={"다음 대원","닫기"};
        if(scene_select(parent,ART_GARRISON,actions,2)!=0)return;
    }
}
 static int field_garrison(u32 parent,u32 t){
    int count=0,used=0;
    char lines[240];
    for(int i=0;i<15;i++){
        u32 army=V(t+0x50654+i*4);
        if(!army||V(army+8)!=t||!V(army+0x1c))continue;
        u32 chief=V(army+0x34);
        used+=FMT(lines+used,"%s%s 제%d군단 / %s %d명",used?" / ":"",V(army)==1?"아군":"타 세력",
                  V(army+0x14),chief&&*(const char *)(chief+0x18)?(const char *)(chief+0x18):"지휘관 미상",V(army+0x1c));
        if(++count%3==0){scene_say(parent,ART_GARRISON,(const char *)(t+0x14),lines);used=0;}
    }
    if(used)scene_say(parent,ART_GARRISON,(const char *)(t+0x14),lines);
    if(!count)message(parent,"현재 이 도시에 주둔한 군단이 없습니다.");
    int held=occupied(t),hq=field_mercenary_hq(V(t+4));
    if(held||hq){
        const char *actions[]={"돌아가기",held?"이곳의 군단을 골라 출발":"상납금 조건","상납금 조건"};
        int choice=scene_select(parent,ART_GARRISON,actions,held&&hq?3:2);
        if(hq&&choice==(held?2:1)){
            scene_say(parent,ART_GARRISON,"본거지 상납금","점령 후 아군 군단을 남기세요. 월 15만 겔더, 1월과 7월은 30만 겔더입니다. 군단을 빼도 수비대나 종전 협약 수비가 있으면 계속 받습니다.");
        }
        if(held&&choice==1){
            u32 a=choose_army(parent,t,-1);
            if(a){int target=field_pick_city(parent,FIELD_ALL);if(target)return order_city_move(parent,target,0,0,a);}
        }
    }
    return 0;
}

static void field_market_report(u32 parent,u32 t){
    u32 city=V(t+4);
    char line[180];int ids[EX_RECIPE_COUNT],count=0;
    if(trade_destination(t)){
        EXRuntime *rt=exp_get(1);
        const char *options[]={"교역품 시세 / 추천 도시","전차·항공기 판매점","닫기"};
        int k=scene_select(parent,ART_TRADE,options,3);
        if(k==0&&rt)market_compare(parent,&rt->save,t);
        if(k!=1)return;
    }
    for(int i=0;i<EX_RECIPE_COUNT;i++)
        if(exp_market_listed(city,EX_RECIPES[i].machine))ids[count++]=i;
    if(!count){message(parent,"이 도시에는 차량/항공기 판매점이 없습니다.");return;}
    /* Three models leave space for navigation and a direct close on every page. */
    for(int base=0;;){
        const char *rows[5];char labels[3][72];
        int n=count-base<3?count-base:3;
        for(int i=0;i<n;i++){
            u32 model=EX_RECIPES[ids[base+i]].machine;
            FMT(labels[i],"%s / %s",EX_MODEL_NAME[model],we_market_allowed(t,model)?"구매 가능":"잠김");
            rows[i]=labels[i];
        }
        if(count>3)rows[n]="다음 쪽";
        rows[n+(count>3)]="닫기";
        u32 first=EX_RECIPES[ids[base]].machine;
        int scene=(first>=6&&first<=16)?ART_TANK_DEALER:ART_AIR_DEALER;
        int choice=scene_select(parent,scene,rows,n+1+(count>3));
        if(choice<0||choice>=n+(count>3))return;
        if(choice==n){base=base+n<count?base+n:0;continue;}
        int id=ids[base+choice];const EXRecipe *r=&EX_RECIPES[id];u32 model=r->machine;
        int is_depot=field_mercenary_hq(city);
        u32 price=is_depot?r->gold+r->gold/3u:EX_RETAIL_PRICE[model];
        if(we_market_allowed(t,model))
            FMT(line,"%s / %d겔더. %s",EX_MODEL_NAME[model],price,is_depot?"본거지 장비 상점에서 구매하면 포룸 정비창으로 인계합니다.":"현지 판매점에서 Ctrl 키를 누르고 두 상품을 차례로 선택하면 비교합니다.");
        else if(id>=EX_RECIPE_LEGEND_END)
            FMT(line,"%s / %d겔더. 파견 귀환 정산 %d회에 설계도 해금.",EX_MODEL_NAME[model],price,id-EX_RECIPE_LEGEND_END+1);
        else FMT(line,"%s / %d겔더. 유적 탐험에서 설계도를 얻으면 구매할 수 있습니다.",EX_MODEL_NAME[model],price);
        scene_say(parent,(model>=6&&model<=16)?ART_TANK_DEALER:ART_AIR_DEALER,(const char *)(t+0x14),line);
    }
}
static int field_focus(u32 parent,int x,int y){
    if(V(parent)!=0x461954||!V(parent+0x38))return 0;
    typedef void (TC *WorldMessage)(u32,u32,int,int);
    /* Same scroll message and viewport offsets as a minimap left-click. */
    ((WorldMessage)0x41c070)(parent,0x1388,x-10,y-5);
    return 1;
}
static int ship_pose(const struct Vessel *,int,int *,int *,int *,int *);
static const char *ship_status(const struct Vessel *);
static int field_ships(u32 parent){
    EXRuntime *rt=exp_get(0);
    int slots[3],count=0,x,y,dx,dy;
    char rows[3][96];const char *opts[4];
    if(rt&&!rt->warning)for(int i=0;i<3;i++){
        const struct Vessel *v=rt->save.fleet+i;
        if(!ship_pose(v,i,&x,&y,&dx,&dy))continue;
        FMT(rows[count],"%d호선 / %s / %s%s",i+1,ship_status(v),town_name(v->dest?v->dest:v->port),v->dest?"행":"");
        opts[count]=rows[count];slots[count++]=i;
    }
    if(!count){message(parent,"정박하거나 항해 중인 선박이 없습니다. 항구에서 선박을 건조하세요.");return 0;}
    opts[count]="뒤로";
    int choice=scene_select(parent,ART_ROUTE,opts,count+1);
    if(choice<0||choice>=count)return 0;
    int slot=slots[choice];
    rt=exp_get(0);
    if(!rt||rt->warning||!ship_pose(rt->save.fleet+slot,slot,&x,&y,&dx,&dy))return 0;
    return field_focus(parent,x/32,y/32);
}
static int field_destination(u32 parent,int id,int military){
    u32 t=town(id),actor=town_actor(id);char text[220];
    if(!t||!actor)return 0;
    int group=we_native_lord(t,2);
    const char *faction=group>=1&&group<=21?(const char *)V(0x4609ac+group*4):0;
    if(!faction||!*faction)faction="독립 지역";
    FMT(text,"%s / 좌표 %d, %d / 공항 %s / 타 세력 %d개 군단 / 수송 %d건 / 탈환 %d건 / 전역 목표 %d건",faction,
        V(actor+0x34),V(actor+0x38),facility(t,20)?"있음":"없음",field_other_armies(t),field_orders(id,1),field_orders(id,0),field_event_goals(id));
    EXRuntime *rt=exp_get(0);
    if(rt&&rt->save.fallen==(u32)id){
      FMT(text,"%s 점령 / 도시 수입 중단 / 포룸 지휘 본부의 방어 상황에서 탈환을 개시하세요.",faction);
    }else if(rt&&rt->save.invader&&rt->save.alert_city==(u32)id){
      FMT(text,"%s 침공 / 남은 기간 %d일 / 지도에서 진군 중인 깃발을 눌러 요격하거나 긴급 방어전을 선택하세요.",
      town_name(raid_homes[rt->save.invader-1]),rt->save.alert_end>now()?rt->save.alert_end-now():0);
    }
    char heading[110];FMT(heading,"%s / 영주 %s",(const char*)(t+0x14),lord_name(t));
    scene_say(parent,ART_ROUTE,heading,text);
    for(;;){
        const char *actions[]={"주둔군/지휘관 확인",military?"이곳으로 전투군단 이동":"이 도시로 군단 이동","뒤로","현지 시세/기체 시장","지도에서 위치 보기"};
        int on_map=V(parent)==0x461954&&V(parent+0x38);
        int choice=scene_select(parent,ART_ROUTE,actions,on_map?5:4);
        if(choice==0){const char *roster[]={"군단/지휘관","군단 소속 대원","도시 대기 영웅/용병","뒤로"};int r=scene_select(parent,ART_GARRISON,roster,4);if(r==2)field_reserve(parent,t);if(r==1)field_people(parent,t);if(r==0 && field_garrison(parent,t))return 1;continue;}
        if(choice==1)return order_city_move(parent,id,military,0,0);
        if(choice==3){field_market_report(parent,t);continue;}
        if(choice==4&&on_map)return field_focus(parent,V(actor+0x34),V(actor+0x38));
        return 0;
    }
}
static int field_city(u32 parent,int id){return field_destination(parent,id,0);}
static int field_troops(u32 parent){
    const char *sides[]={"아군 주둔 도시","타 세력 주둔 도시","뒤로"};
    int side=scene_select(parent,ART_GARRISON,sides,3);
    if(side<0||side>1)return 0;
    int id=field_pick_city(parent,side?FIELD_OTHER:FIELD_FRIENDLY);
    return id&&field_city(parent,id);
}
static void field_notebook(u32 parent){
    for(;;){
        int on_map=V(parent)==0x461954&&V(parent+0x38);
        const char *modes[]={"도시명으로 찾기","수송/탈환/전역 목표 도시","주둔군별 찾기","공항이 있는 도시",on_map?"내 선박 찾기 / Esc 닫기":"닫기"};
        const int filters[]={FIELD_ALL,FIELD_CONTRACT,FIELD_FRIENDLY,FIELD_AIRPORT};
        int choice=scene_select(parent,ART_ROUTE,modes,5);
        if(choice==4&&on_map){if(field_ships(parent))return;continue;}
        if(choice<0||choice>=4)return;
        int filter=filters[choice];
        if(filter==FIELD_FRIENDLY){if(field_troops(parent))return;continue;}
        int id=field_pick_city(parent,filter);
        if(id&&field_city(parent,id))return;
    }
}

/* F8 quick routes. Build every row from the live ledger and route through the
   existing confirmations. Opening the guide never advances time or a quest. */
static void guide_quests(u32 parent){
    int ids[3],count=0;char rows[3][120];const char *opts[5];
    for(int state=3;state>=1;state--)for(int i=0;i<3;i++){
        u32 *c=card(i);
        if(!c||STATUS(c)!=(u32)state||ID(c)>=WORLD_EVENT_COUNT)continue;
        ids[count]=i;
        quest_row(c,rows[count]);
        opts[count]=rows[count];count++;
    }
    if(!count){
        message(parent,"새 의뢰는 시간이 지나면 도착합니다. 본편 조건은 F8 본편 사건(E)에서 확인하세요.");
    }
    opts[count]="수송·탈환 목표 도시 찾기";
    opts[count+1]="닫기";
    int k=scene_select(parent,ART_LOGBOOK,opts,count+2);
    if(k==count){
        int city=field_pick_city(parent,FIELD_CONTRACT);
        if(city)field_city(parent,city);
        return;
    }
    if(k<0||k>=count)return;
    int slot=ids[k];u32 *c=card(slot);
    if(!c||ID(c)>=WORLD_EVENT_COUNT)return;
    int offer=STATUS(c)==1;
    int result=detail(parent,slot);
    /* Newly accepted travel orders can be issued without reopening F8. */
    c=card(slot);
    if(offer&&result==1&&c&&STATUS(c)==2&&ID(c)<WORLD_EVENT_COUNT&&TRAVELLING(c)&&c[2]){
        char target[80];FMT(target,"%s 군단 이동",town_name(c[2]));
        const char *next[]={target,"나중에 이동"};
        if(scene_select(parent,ART_ROUTE,next,2)==0)quest_move(parent,c);
    }
}

/* Finish a country already taken before suggesting a fresh capital. */
static void guide_nation(u32 parent,EXRuntime *rt){
    EXSave *s=&rt->save;
    int next=-1,rank=0;
    for(int i=0;i<NS_COUNT;i++){
        int flags=s->guards[0][i];
        if((flags&NS_SETTLED)||realm_lock(s,i))continue;
        u32 t=town(realms[i].capital);
        if(!t)continue;
        int score=flags&NS_RULE?3:national_commander(t)?2:1;
        if(score>rank){next=i;rank=score;}
    }
    if(next<0){message(parent,"현재 진행할 국가가 없습니다. 수도 공략에서 각 수도의 사건 조건을 확인하세요.");return;}
    const Realm *r=realm_at(next);
    int target=rank==3?r->goal:r->capital;
    char text[200];const char *actions[]={"도시 정보 / 군단 이동","닫기","점령전 / 영주 임명"};
    if(rank==3){
        FMT(text,"%s에 전투군단을 남기고 다른 군단을 %s에 보내세요. 현지 수비대 %d/%d단계 · 단계당 20만 겔더.",town_name(r->capital),town_name(target),s->militia[target],r->rank);
        actions[2]="현지 수비대 편성";
    }else{
        FMT(text,"%s · %s %d/3. %s. 지휘관이 있는 전투군단을 남기세요. 안정화 포상 %d만 겔더.",town_name(target),siege_next(s,next+6),siege_stage(s,next+6),rank==2?"전투군단 주둔 중":"전투군단 필요",r->level);
    }
    scene_say(parent,80,r->title,text);
    int here=ui_town(parent)&&ui_town(parent)==town(target);
    int pick=scene_select(parent,ART_GARRISON,actions,here?3:2);
    if(pick==0)field_destination(parent,target,1);
    if(pick==2&&here){
        if(rank==3)district_guard(parent,s,target,-1);
        else national_council(parent,rt,next);
    }
}
/* Keep the same live garrison test as campaign_patch.eligible, once per city. */
static int guide_blockers(int faction,unsigned char *ids){
    int count=0;
    for(int id=1;id<=62;id++){
        u32 city=town(id);if(!city)continue;
        for(int slot=0;slot<15;slot++){
            u32 unit=V(city+0x50654+slot*4);
            if(!unit||V(unit)!=raid_homes[faction]-51||!V(unit+0x14)||(int)V(unit+0x1c)<=0)continue;
            ids[count++]=id;break;
        }
    }
    return count;
}
static int guide_liberation(u32 parent,int faction,const unsigned char *ids,int count){
    char back[96];
    FMT(back,"본거지 목록으로 / %s · %d곳",town_name(raid_homes[faction]),count);
    for(int base=0;;){
        char rows[3][48],more[40];const char *choices[5];
        int n=count-base<3?count-base:3;
        for(int j=0;j<n;j++){
            FMT(rows[j],"해방 / %s",town_name(ids[base+j]));
            choices[j]=rows[j];
        }
        int end=n;
        if(count>3){
            FMT(more,"%s · %d/%d",base+n<count?"다음 도시":"첫 도시로",base/3+1,(count+2)/3);
            choices[end++]=more;
        }
        choices[end]=back;
        int pick=scene_select(parent,ART_ROUTE,choices,end+1);
        if(pick<0||pick>=end)return 0;
        if(pick==n){base=base+n<count?base+n:0;continue;}
        if(field_destination(parent,ids[base+pick],1))return 1;
    }
}
static void guide_empire(u32 parent,EXRuntime *rt,int held,u32 mask){
    EXSave *s=&rt->save;
    char detail[80],bases[48],office[48],meeting[48];
    const char *actions[]={"본거지 / 해방 도시 찾기","수도 공략 / 제국 지도 · 수비대","영지와 통치 / 연합 전선 · 전리품",detail,"닫기"};
    if(s->crown){
        int settled=0,peace=0;
        for(int i=0;i<NS_COUNT;i++)settled+=(s->guards[0][i]&NS_SETTLED)!=0;
        for(int i=0;i<6;i++)peace+=(s->peace>>i)&1;
        FMT(detail,"다음 통치 목표 / 종전 %d/6 · 안정화 %d/%d",peace,settled,NS_COUNT);
    }else{
        u32 cash=V(resource(0));
        int built=facility(town(1),3);
        FMT(bases,"본거지 %d/3 · 해방 도시 찾기",held>3?3:held);
        FMT(office,"포룸 정부청사 %s · 귀환",built?"완공":"미완공");
        if(cash<5000000u)FMT(meeting,"선포 회의 · 부족 %d겔더",5000000u-cash);
        else FMT(meeting,"선포 회의 · %s",held>=3&&built?"조건 충족":"500만 겔더 확보");
        actions[0]=bases;actions[1]=office;actions[2]=meeting;
        FMT(detail,"선포 조건 %d/3 / 자세히 보기",
            (held>=3)+built+(cash>=5000000u));
    }
    int k;
    while((k=scene_select(parent,80,actions,5))==3){
        if(s->crown){guide_nation(parent,rt);return;}
        scene_say(parent,80,"제국 선포 조건","본거지 3곳을 점령하고 포룸에 정부청사를 완공하세요. 선포 비용은 500만 겔더입니다. 점령지에 전투군단을 남기세요.");
    }
    if(k==1){
        if(s->crown)nation_menu(parent,s);
        else field_city(parent,1);
        return;
    }
    if(k==2){
        if(!ui_town(parent)){message(parent,"도시 화면에서 F8 제국 목표(6)를 열어 회의를 진행하세요.");return;}
        dominion_menu(parent,s);return;
    }
    if(k!=0)return;
    for(int base=0;;){
        char rows[3][64];const char *choices[5];
        unsigned char ids[3][62];int remaining[3];
        for(int j=0;j<3;j++){
            int i=base+j;
            remaining[j]=mask&(1u<<i)?0:guide_blockers(i,ids[j]);
            if(mask&(1u<<i))FMT(rows[j],"[점령] %s",town_name(raid_homes[i]));
            else if(remaining[j])FMT(rows[j],"[해방 필요 %d곳] %s",remaining[j],town_name(raid_homes[i]));
            else FMT(rows[j],"[공격 가능] %s / %s",town_name(raid_homes[i]),siege_next(s,i));
            choices[j]=rows[j];
        }
        choices[3]=base?"이전 용병단 · 2/2":"다음 용병단 · 1/2";choices[4]="닫기";
        int choice=scene_select(parent,ART_GARRISON,choices,5);
        if(choice==3){base=3-base;continue;}
        if(choice<0||choice>=3)return;
        if(remaining[choice]){
            if(guide_liberation(parent,base+choice,ids[choice],remaining[choice]))return;
            continue;
        }
        field_destination(parent,raid_homes[base+choice],1);
        return;
    }
}

static void guide_recruits(u32 parent,EXRuntime *rt){
    EXSave *s=&rt->save;
    int ready=0;u32 soon=0;
    for(int i=0;i<8;i++)if(company_hireable(s,i,1)){
        u32 days=s->recruit_until[i]-now();
        ready++;if(!soon||days<soon)soon=days;
    }
    char line[200],inn[72];
    FMT(line,"일반·영웅 포획 %s / 영웅 %d/7 · 일반 %d명 · 떠돌이 %d명. 영웅과 일반은 감옥에서 계약하고 떠돌이는 석방 후 90일 안에 주점에서 영입하세요.",
        s->prefs&PREF_NO_OFFER?"꺼짐":"5%",hero_count(s),soldier_count(s),roaming_count(s));
    scene_say(parent,88,"포룸 인사 안내",line);
    if(!town(1)||ui_town(parent)!=town(1)){
        const char *move[]={"포룸 위치 / 군단 이동","닫기"};
        if(scene_select(parent,ART_ROUTE,move,2)==0)field_city(parent,1);
        return;
    }
    if(ready)FMT(inn,"주점 %d명 / 최단 %d일",ready,soon);
    else FMT(inn,"주점 / 떠돌이 현황");
    const char *choices[]={"감옥 / 영입·석방",inn,"포획 설정","닫기"};
    int k=scene_select(parent,88,choices,4);
    if(k==0)prison_menu(parent,rt);
    if(k==1)company_menu(parent,rt);
    if(k==2)settings_menu(parent,s);
}

static void guide_tools(u32 parent,EXRuntime *rt){
    const char *choices[]={"자동 전투 / SKIP","군사 연구","기체 생산 / 훈련","정비창 기체 강화","닫기"};
    int k=scene_select(parent,ART_COMMAND,choices,5);
    if(k<0||k>3)return;
    if(!k){
        scene_say(parent,ART_GARRISON,"전투 조작","전투 중 F5로 스킬을 자동 사용하며 빠르게 진행합니다. F2 기본, F3 6배, F4 10배 중 하나를 누르면 자동 진행을 멈춥니다.");
        return;
    }
    if(!town(1)||ui_town(parent)!=town(1)){
        message(parent,"포룸 도시 화면에서 F8 연구·강화(9)를 열면 바로 실행할 수 있습니다.");
        field_city(parent,1);return;
    }
    if(k==1)military_school(parent,&rt->save);
    if(k==2)command_menu(parent,rt);
    if(k==3)workshop(parent,&rt->save);
}

static void field_guide(u32 parent){
    EXRuntime *rt=exp_get(1);
    if(!rt){message(parent,"작전 정보를 읽지 못했습니다. 월드맵에서 다시 열어 주세요.");return;}
    EXSave *s=&rt->save;
    int held=0,ready=0,progressing=0,offers=0;
    u32 mask=G(94)==0x43504e31u?G(96)&63u:0;
    for(int k=0;k<6;k++)held+=(mask>>k)&1;
    for(int i=0;i<3;i++){
        u32 *c=card(i);
        if(!c||ID(c)>=WORLD_EVENT_COUNT)continue;
        if(STATUS(c)==3)ready++;
        if(STATUS(c)==2||(STATUS(c)==1&&(c[7]&ON_SITE)))progressing++;
        else if(STATUS(c)==1)offers++;
    }
    char quest[72],realm[72],jail[72];
    if(ready)FMT(quest,"의뢰 보상 정산 %d건",ready);
    else FMT(quest,"의뢰 / 진행 %d · 소식 %d",progressing,offers);
    if(s->crown)FMT(realm,"제국 통치 / 본거지 · 수도 공략");
    else FMT(realm,"제국 선포 / 본거지 %d/3",held>3?3:held);
    FMT(jail,"포로 영입 %d명 / 주점",hero_count(s)+soldier_count(s)+roaming_count(s));
    const char *choices[]={quest,realm,jail,"전투·연구·생산·강화","닫기"};
    int k=scene_select(parent,ART_LOGBOOK,choices,5);
    if(k==0)guide_quests(parent);
    if(k==1)guide_empire(parent,rt,held,mask);
    if(k==2)guide_recruits(parent,rt);
    if(k==3)guide_tools(parent,rt);
}

/* Open the same six-slot frame used by the city office (42f2b1).
   The frame owns confirmation, serialization, restore and subsequent transitions. */
static void field_save_board(u32 parent){
    u32 stack=V(0x48cc1c);
    if(!stack||G(19)||(G(82)&3)||expedition_battle_active()||V(0x4880e0))return;
    if(V(parent)!=0x461954&&V(parent)!=0x462738)return;
    u32 frame=((Allocate)0x450452)(0x54);
    if(!frame){message(parent,"기록 창을 열 수 없습니다.");return;}
    typedef u32 (TC *Construct)(u32);
    ((Construct)0x426580)(frame);
    V(frame)=0x462764;
    ((T1)0x4438f0)(stack,frame);
}
