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
        if(filter==FIELD_TRADE&&!trade_destination(t))continue;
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
            scene_say(parent,ART_GARRISON,"본거지 상납금","점령 후 아군 군단을 남기세요. 월 15만 겔더, 1월과 7월은 30만 겔더입니다. 철수하면 상납이 끊깁니다.");
        }
        if(held&&choice==1){
            u32 a=choose_army(parent,t,-1);
            if(a){int target=field_pick_city(parent,FIELD_ALL);if(target)return order_city_move(parent,target,0,0,a);}
        }
    }
    return 0;
}

static void field_market_report(u32 parent,u32 t){
    u32 home=town_actor(1),city=V(t+4),actor=town_actor(city);
    char line[180];int ids[EX_RECIPE_COUNT],count=0;
    if(home&&actor&&trade_destination(t)){
        FMT(line,"포룸 출발 화물 / 매입가의 %d%%에 판매. 계약과 적재는 포룸에서 진행합니다.",trade_quote(100,dist(home,actor)));
        scene_say(parent,ART_TRADE,(const char *)(t+0x14),line);
    }else message(parent,"이 도시는 포룸 출발 교역품의 판매처가 아닙니다.");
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
static int field_city(u32 parent,int id){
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
        const char *actions[]={"주둔군/지휘관 확인","이 도시로 군단 이동","뒤로","현지 시세/기체 시장","지도에서 위치 보기"};
        int on_map=V(parent)==0x461954&&V(parent+0x38);
        int choice=scene_select(parent,ART_ROUTE,actions,on_map?5:4);
        if(choice==0){const char *roster[]={"군단/지휘관","군단 소속 대원","도시 대기 영웅/용병","뒤로"};int r=scene_select(parent,ART_GARRISON,roster,4);if(r==2)field_reserve(parent,t);if(r==1)field_people(parent,t);if(r==0 && field_garrison(parent,t))return 1;continue;}
        if(choice==1)return order_city_move(parent,id,0,0,0);
        if(choice==3){field_market_report(parent,t);continue;}
        if(choice==4&&on_map){
            typedef void (TC *WorldMessage)(u32,u32,int,int);
            /* Same scroll message and viewport offsets as a minimap left-click. */
            ((WorldMessage)0x41c070)(parent,0x1388,(int)V(actor+0x34)-10,(int)V(actor+0x38)-5);
            return 1;
        }
        return 0;
    }
}
static void field_notebook(u32 parent){
    for(;;){
        const char *modes[]={"도시명으로 찾기","수송/탈환/전역 목표 도시","주둔군별 찾기","공항이 있는 도시","닫기"};
        const int filters[]={FIELD_ALL,FIELD_CONTRACT,FIELD_FRIENDLY,FIELD_AIRPORT};
        int choice=scene_select(parent,ART_ROUTE,modes,5);
        if(choice<0||choice>=4)return;
        int filter=filters[choice];
        if(filter==FIELD_FRIENDLY){
            const char *sides[]={"아군 주둔 도시","타 세력 주둔 도시","뒤로"};
            int side=scene_select(parent,ART_GARRISON,sides,3);
            if(side<0||side>1)continue;
            if(side==1)filter=FIELD_OTHER;
        }
        int id=field_pick_city(parent,filter);
        if(id&&field_city(parent,id))return;
    }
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
