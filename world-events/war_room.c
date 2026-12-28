/* F8 command board. Every button opens an existing screen, which keeps its
   own prices, confirmations and guards. The opt-in L page records confirmed actions in the same campaign. */
enum { WR_CLOSE=1, WR_TODO, WR_KEYS=5, WR_TRADE=WR_KEYS, WR_PORT, WR_SHIPS,
       WR_ATLAS, WR_DEFEND, WR_EMPIRE, WR_HQ, WR_JAIL, WR_TOOLS,
       WR_QUESTS, WR_AWAY, WR_STORY, WR_FIND, WR_TROOPS, WR_TOUR, WR_CALENDAR,
       WR_SAVE, WR_BOOK, WR_COUNT,
       /* Reached from a to-do row only. */
       WR_SHIP, WR_SETTLE, WR_CARGO, WR_BANDS };
enum { WR_GLOW=40, WR_HARBOR, WR_CONFIRM };
enum { WR_TODOS=3 };
typedef struct {char text[60];unsigned char act,arg,icon,tone;} WarTodo;
typedef struct {
    u32 native[15];    /* 412f40 initializes bytes 00..3b */
    int hot,down,n;
    WarTodo todo[WR_TODOS];
    int more,help,here,map;
    unsigned char badge[WR_COUNT];
    char line[4][2][60];
    EXSave *campaign;
    int choice;
    const char *glow_note;
} WarRoom;
static const char *const war_label[]={
    "교역소","항만·조선소","선박 찾기",
    "작전 지도","방어·탈환","제국 목표",
    "지휘 본부","포로·영입","연구·강화",
    "전역 의뢰","해외 파견","본편 사건",
    "도시 찾기","주둔군","자동 공연","행사표","저장·기록","조작 안내"
};
static const char *const war_tip[]={
    "상품을 사고팔고 왕복 교역로와 상회 투자를 봅니다. 교역하지 않는 곳에서는 교역 도시를 고릅니다.",
    "선박을 건조·수리하고 화물을 싣습니다. 해적과 폭풍을 만난 배에도 여기서 명령합니다.",
    "바다에 있는 내 선박으로 지도를 옮깁니다. 월드맵에서만 쓸 수 있습니다.",
    "도시와 본거지를 보고 군단에 이동, 수비와 공성을 지시합니다.",
    "공격받는 도시를 구하거나 빼앗긴 도시를 되찾습니다.",
    "제국 선포 조건과 다음 수도, 해방할 도시를 확인합니다.",
    "훈련과 생산 예약, 인사, 자동 저장을 설정합니다. 포룸 도시 화면에서만 쓸 수 있습니다.",
    "포로와 계약하거나 석방하고 주점에서 영입할 인물을 봅니다.",
    "연구와 자동 전투, 기체 강화를 관리합니다. 실행은 포룸 도시 화면에서 합니다.",
    "새 의뢰를 수락하고 끝난 의뢰의 보상을 받습니다.",
    "파견대를 보내고 유적과 설계도 장부를 봅니다.",
    "본편 이야기의 지금 단계와 다음 조건을 확인합니다.",
    "도시 이름을 골라 그 위치로 이동합니다.",
    "내 군단이 어디에 있는지 찾아 바로 이동합니다.",
    "민간 군단의 순회 공연을 켜고 휴식 일수를 봅니다.",
    "이번 달과 다음 달의 행사와 혜택을 봅니다.",
    "직접 저장하거나 자동 저장 기록을 불러옵니다.",
    "단축키와 표시의 뜻을 봅니다."
};
static const unsigned char war_keys[]="123456789QWEASDFGH";

static void war_add(WarTodo *list,int *n,int act,int arg,int icon,int tone,const char *text){
    if(*n>=WR_TODOS){++*n;return;}
    WarTodo *w=list+(*n)++;
    hud_copy(w->text,text,sizeof(w->text)-1);
    w->act=act;w->arg=arg;w->icon=icon;w->tone=tone;
}
static int war_held(void){
    int n=0;
    for(int i=0;i<6;i++)n+=atlas_held(i);
    return n;
}
static int war_quests(int state){
    int n=0;
    for(int i=0;i<3;i++){
        u32 *c=card(i);
        n+=c&&STATUS(c)==(u32)state&&ID(c)<WORLD_EVENT_COUNT;
    }
    return n;
}
static int war_runs(const EXSave *s,int state){
    int n=0;
    for(int i=0;i<4;i++)n+=state?s->runs[i].status==(u32)state:s->runs[i].status!=0;
    return n;
}
static int war_on_site(void){
    int n=0;
    for(int i=0;i<3;i++){u32 *c=card(i);n+=c&&STATUS(c)==1&&(c[7]&ON_SITE)&&ID(c)<WORLD_EVENT_COUNT;}
    return n;
}
static int war_imports(const Vessel *v){
    for(int g=0;v->state==SL_DOCK&&g<GOODS;g++)
        if(v->lot[g].units&&lot_origin(v->lot+g)!=v->port)return 1;
    return 0;
}
/* Most urgent first. Suggestions fill whatever is left. */
static int war_todo(EXSave *s,WarTodo *list){
    char text[128];int n=0,ships=0,count,held=0;
    if(s->alert_city){
        FMT(text,"%s %s / %d일 남음",town_name(s->alert_city),s->fallen?"탈환전":"긴급 방어",s->alert_end>now()?s->alert_end-now():0);
        war_add(list,&n,WR_DEFEND,0,PIC_BATTLE,68,text);
    }else if(s->fallen){
        FMT(text,"%s 함락 / 탈환 개시 가능",town_name(s->fallen));
        war_add(list,&n,WR_DEFEND,0,PIC_BATTLE,68,text);
    }
    /* Ships wait for orders; cities with a deadline do not. */
    for(int i=0;i<3;i++){
        const Vessel *v=s->fleet+i;
        ships+=v->type!=0;
        if(v->state<SL_PIRATE)continue;
        FMT(text,"%d호선 %s / 항해 중단, 대응 필요",i+1,ship_status(v));
        war_add(list,&n,WR_SHIP,i,PIC_SHIP,68,text);
    }
    for(int i=0;i<6;i++)if(band_live(s,i)&&s->bands[i].stage==BAND_LOOT){
        remnant_status(s,i,text);
        war_add(list,&n,WR_BANDS,0,PIC_BATTLE,68,text);
    }
    if((count=war_quests(3))){
        FMT(text,"의뢰 완료 / 보상 정산 %d건",count);
        war_add(list,&n,WR_SETTLE,0,PIC_GOLD,32,text);
    }
    if((count=war_on_site())){
        FMT(text,"의뢰 현장 도착 %d건 / 응답 대기",count);
        war_add(list,&n,WR_SETTLE,0,PIC_ORDER,32,text);
    }
    int glow=ag_status(s)==1?ag_vessel(s):-1;
    if(glow>=0){
        FMT(text,"잔광 해협 / %s 입항 · 신호 결정",town_name(s->fleet[glow].port));
        war_add(list,&n,WR_GLOW,0,PIC_SHIP,32,text);
    }
    if((count=war_runs(s,3))){
        FMT(text,"해외 파견 귀환 / 정산 %d팀",count);
        war_add(list,&n,WR_AWAY,1,PIC_GOLD,32,text);
    }
    for(int i=0;i<9;i++){
        const CargoHold *h=s->holds+i;
        if(!h->chief)continue;
        u32 a=caravan_army(s,i),t=a?xb_station(a):0;
        if(!t||xb_import(h,t)<0)continue;
        FMT(text,"제%d군단 화물 도착 / %s에서 매각",i+1,town_name(V(t+4)));
        war_add(list,&n,WR_CARGO,i,PIC_GOLD,32,text);
    }
    for(int i=0;i<3;i++){
        const Vessel *v=s->fleet+i;
        if(!war_imports(v))continue;
        FMT(text,"%d호선 입항 / %s에서 화물 매각",i+1,town_name(v->port));
        war_add(list,&n,WR_SHIP,i,PIC_SHIP,32,text);
    }
    for(int i=0;i<10&&s->part_queue[i][0];i++)held|=s->part_queue[i][3];
    if(held||(s->alerts&(8|32))){
        FMT(text,"예약 보류 /%s%s%s · 시설과 자금 확인",s->alerts&8?" 훈련":"",s->alerts&32?" 기체":"",held?" 부품":"");
        war_add(list,&n,WR_HQ,0,PIC_TOOLS,210,text);
    }
    for(int i=0;i<6;i++)if(remnant_status(s,i,text)==2)
        war_add(list,&n,WR_BANDS,0,PIC_BASE,210,text);
    if((count=war_quests(1)-war_on_site())){
        FMT(text,"새 의뢰 소식 %d건 / 수락 대기",count);
        war_add(list,&n,WR_QUESTS,0,PIC_ORDER,210,text);
    }
    ObjectiveLines goal;
    goal.count=0;
    hud_native(&goal);hud_rework(&goal);
    if(!goal.count)hud_story(&goal);
    if(goal.count)war_add(list,&n,goal.kind[0]==HUD_STORY?WR_STORY:WR_QUESTS,0,
                          goal.kind[0]==HUD_STORY?PIC_FLAG:PIC_ORDER,80,goal.row[0]);
    if(glow<0&&ag_status(s)==1){
        FMT(text,"잔광 해협 %d/3 / %s",AG_ROW(s)[1]/2,ag_order(s));
        war_add(list,&n,WR_GLOW,0,PIC_SHIP,145,text);
    }
    if((count=war_runs(s,0))<4){
        FMT(text,"해외 파견 빈자리 %d팀",4-count);
        war_add(list,&n,WR_AWAY,0,PIC_COMPASS,145,text);
    }
    if(!ships)war_add(list,&n,WR_PORT,0,PIC_SHIP,145,V(resource(0))<300000?"보유 선박 없음 / 30만 겔더부터 건조":"보유 선박 없음 / 항만에서 건조");
    if(!s->crown){
        count=war_held();
        FMT(text,"제국 선포 준비 / 본거지 %d/3",count>3?3:count);
        war_add(list,&n,WR_EMPIRE,0,PIC_CROWN,145,text);
    }else war_add(list,&n,WR_EMPIRE,0,PIC_CROWN,145,"제국 통치 / 다음 수도와 본거지");
    return n;
}
static void war_rows(WarRoom *w,EXSave *s){
    w->n=war_todo(s,w->todo);
    w->more=0;
    if(w->n>WR_TODOS){w->more=w->n-WR_TODOS;w->n=WR_TODOS;}
}
static void war_refresh(WarRoom *w,EXSave *s){
    int state[6]={0},load=0,sea=0,rule=0,calm=0,bands=0,train,make,part=0,hire=0;
    char (*l)[2][60]=w->line;
    war_rows(w,s);
    for(int i=0;i<3;i++){
        state[s->fleet[i].state]++;
        sea+=ship_units(s->fleet+i);
    }
    for(int i=0;i<9;i++)load+=load_count(s->holds+i);
    for(int i=0;i<NS_COUNT;i++){
        rule+=(s->guards[0][i]&NS_RULE)!=0;
        calm+=(s->guards[0][i]&NS_SETTLED)!=0;
    }
    train=s->school?s->students:0;make=s->factory?s->repeat:0;
    for(int i=0;i<3;i++){
        if(s->pending[0][i][0])train+=s->pending[0][i][1];
        if(s->pending[1][i][0])make+=s->pending[1][i][1];
    }
    for(int i=0;i<10&&s->part_queue[i][0];i++)part++;
    for(int i=0;i<8;i++)hire+=company_hireable(s,i,1);
    for(int i=0;i<6;i++)bands+=band_live(s,i);
    int stopped=state[SL_PIRATE]+state[SL_STORM],news=war_quests(1),done=war_quests(3),back=war_runs(s,3);
    FMT(l[0][0],"정박 %d  항해 %d  정지 %d  건조 %d",state[SL_DOCK],state[SL_SAIL],stopped,state[SL_BUILD]);
    FMT(l[0][1],"화물 군단 %d · 선박 %d",load,sea);
    FMT(l[1][0],"본거지 %d/6 영주 %d/%d 안정 %d",war_held(),rule,NS_COUNT,calm);
    if(s->alert_city||s->fallen)FMT(l[1][1],"%s / %s",s->fallen?"탈환 필요":"긴급 방어",town_name(atlas_urgent(s)));
    else FMT(l[1][1],"방어 평시 / 잔당 %d부대",bands);
    FMT(l[2][0],"예약 훈련 %d  기체 %d  부품 %d",train,make,part);
    FMT(l[2][1],"포로 %d명 · 영입 %d명",soldier_count(s)+hero_count(s)+roaming_count(s),hire);
    FMT(l[3][0],"의뢰 소식 %d  진행 %d  정산 %d",news-war_on_site(),war_quests(2)+war_on_site(),done);
    FMT(l[3][1],"파견 출동 %d  정산 %d",war_runs(s,1)+war_runs(s,2),back);
    w->badge[WR_PORT]=stopped;
    w->badge[WR_DEFEND]=s->alert_city||s->fallen;
    w->badge[WR_JAIL]=hire;
    w->badge[WR_QUESTS]=news+done;
    w->badge[WR_AWAY]=back;
}
/* A page of the existing modal board, painted by the original 8-bit HUD. */
typedef struct {const char *name,*story,*a,*b,*outA,*outB;} AGScene;
static const AGScene ag_scenes[]={
    {"재로 덮인 부두","화산재에 묻힌 등대 아래, 피난민들이 빈 통을 두드려 배를 부릅니다.",
     "급수선을 먼저 댄다","검문선을 들인다","아이들이 들고 온 물통에 첫 빗물이 찼습니다.","군의관이 부두를 열고 선체에 덧판을 댔습니다."},
    {"재의 등대","등대지기의 수첩에 짧은 빛 세 번이 적혀 있습니다. 해군은 원본을 요구합니다.",
     "신호를 베껴 둔다","원본을 넘긴다","첫 등불 아래 피난선의 암호가 떠올랐습니다.","푸른 군기가 첫 등대에 걸렸습니다."},
    {"줄을 끊은 배","예인줄이 끊긴 피난선이 암초로 밀립니다. 뒤편에 군수선도 멈춰 섰습니다.",
     "피난선을 예인한다","군수선을 호위한다","밧줄 끝에서 젖은 편지 한 묶음을 건네받았습니다.","군수선의 정비병들이 갑판으로 건너왔습니다."},
    {"유리 등대","금이 간 렌즈 너머로 구조 신호가 반짝입니다. 낯선 배가 답신을 기다립니다.",
     "거울로 답한다","해군 주파수를 쓴다","배 한 척이 등대 암호를 빛으로 읽어 주었습니다.","포대의 탐조등이 두 번째 수로를 비췄습니다."},
    {"소금 창고","창고의 마지막 석유를 두고 등대지기와 순찰대장이 서로 다른 장부를 내밉니다.",
     "대피소에 등유를 댄다","순찰선을 보급한다","소금 창고의 창마다 조그만 불꽃이 피었습니다.","순찰대가 항구의 바깥 길을 열었습니다."},
    {"북쪽 등대","마지막 심지가 둘로 갈라졌습니다. 불을 아끼려면 등대의 높이를 낮춰야 합니다.",
     "낮은 불을 이어 간다","망루를 환히 밝힌다","낮은 빛을 따라 작은 어선들이 모여들었습니다.","세 등대의 망루가 구름 위까지 빛을 던졌습니다."}
};
static const char *const ag_end[]={
    "","흰 불을 본 수송선들이 돌아옵니다. 왕실이 함대의 항구세를 나눠 냅니다.",
    "등대를 끄자 수평선 아래로 검은 돛들이 사라집니다. 마지막 피난선까지 무사합니다.",
    "높은 불은 함대로, 낮은 불은 피난선으로 향합니다. 서로 다른 두 항로에 아침이 옵니다."
};
static const char *const ag_signal[]={"","흰 불을 올린다","등불을 끈다","두 불을 나눈다"};
static int ag_price(int step,const Vessel *v){
    if(step%2)return 0;
    return (step+4)*(ag_import(v)?500:1000);
}
static void ag_choose(WarRoom *w,int pick){
    EXSave *s=w->campaign;
    unsigned char *r=AG_ROW(s);
    int status=ag_status(s),step=r[1];
    w->glow_note=0;
    if(!status){
        if(pick==1){r[0]=0x53;r[12]=0x61;w->glow_note="작전 수락 · P로 항만을 열어 포룸 밖 새 항구로 출항하세요.";}
        return;
    }
    if(status!=1||pick<1||pick>(step==6?3:2))return;
    if(w->choice!=pick)w->choice=0;
    int slot=ag_vessel(s);
    if(slot<0){w->glow_note="도착한 배가 없습니다. P로 항만을 확인하세요.";return;}
    Vessel *v=s->fleet+slot;
    int cost=step<6&&pick==1?ag_price(step,v):0;
    if(pick==3&&(ag_trust(r)<2||!ag_cipher(r))){w->glow_note="두 불을 나누려면 신뢰 2 이상과 암호가 필요합니다.";return;}
    if(cost>V(resource(0))){w->glow_note="겔더가 부족합니다. 교역을 하거나 다른 결정을 선택하세요.";return;}
    if(w->choice!=pick){w->choice=pick;return;}
    w->choice=0;
    if(step==6){r[11]=pick;return;}
    V(resource(0))-=cost;
    if(pick==2)v->hp=v->hp>92?100:v->hp+8;
    if(step==5&&pick==1)v->hp=v->hp>85?100:v->hp+15;
    r[2+step/2]=ag_code(v->port);
    r[5+step]=pick;
    r[1]++;
    /* Ships already waiting at other new ports keep their arrival. Forum
       still needs a voyage made after the third light. */
    if(r[1]==6)for(int i=0;i<3;i++)r[13+i]=0;
}
static void ag_button(CmdPanel *p,int x,int y,int width,int height,int hot,int accent){
    cmd_box(p,x,y,width,height,hot?209:88);
    cmd_box(p,x+1,y+1,width-2,height-2,hot?90:92);
    cmd_box(p,x+1,y+1,width-2,1,hot?240:89);
    cmd_box(p,x+1,y+height-2,width-2,1,95);
    cmd_box(p,x+1,y+1,3,height-2,accent);
    if(hot)coast_frame(p,x,y,width,height,209);
}
/* The hand-painted horizon is static. The three towers, return port,
   light signals, town labels and tug follow the live campaign record. */
static void ag_coast(CmdPanel *p,const unsigned char *r,int n,int finale){
    coast_panel(p,13,47,598,103,0,2);
    coast_frame(p,12,46,600,105,88);
    for(int i=0;i<4;i++){
        int x=78+i*148,on=i<n,lit=on||i==3&&finale,active=i==n&&!finale;
        int c=lit?209:active?106:87;
        if(i<3)for(int j=0;j<13;j++){
            int y=110-(j<6?j:12-j)/2;
            cmd_box(p,x+18+j*9,y-1,6,4,94);
            cmd_box(p,x+19+j*9,y,4,2,on?209:87);
        }
        for(int j=0;j<5;j++){
            cmd_box(p,x-15-j*3,100+j,30+6*j,1,j==0?99:95);
            cmd_box(p,x-13+(j*11)%23,105+j*2,13-j*2,1,lit?240:89);
        }
        if(i<3){
            if(finale==2)c=91;
            if(lit&&finale!=2)for(int j=0;j<46;j++){
                int h=2+j/6;
                for(int k=0;k<h;k++)if(j<11||((j+k)&1))
                    cmd_box(p,x+6+j,74-j/7+k,1,1,j<9?209:j<24?240:17);
                if(finale==3)cmd_box(p,x-8-j,75+j/10,1,1,j<8?209:240);
            }
            for(int j=0;j<21;j++){
                int w=6+j/7,band=j>8&&j<14;
                cmd_box(p,x-w,80+j,2*w+1,1,95);
                cmd_box(p,x-w+1,80+j,2*w-1,1,band?74:151);
                cmd_box(p,x-w+1,80+j,w+2,1,band?71:49);
                cmd_box(p,x-w+1,80+j,2,1,band?68:208);
            }
            cmd_box(p,x-9,79,19,2,95);cmd_box(p,x-7,71,15,8,95);
            cmd_box(p,x-6,72,13,1,240);
            for(int j=-1;j<=1;j++)cmd_box(p,x-1+4*j,73,3,5,c);
            cmd_box(p,x-1,93,4,8,95);cmd_box(p,x,94,1,2,c);
            cmd_box(p,x,84,2,3,95);
            for(int j=0;j<6;j++){
                cmd_box(p,x-j-1,65+j,3+2*j,1,95);
                cmd_box(p,x-j,65+j,j+1,1,68);
                cmd_box(p,x+1,65+j,j,1,73);
            }
            cmd_box(p,x,58,1,7,95);cmd_box(p,x-1,58,3,2,209);
        }else{
            cmd_box(p,x-21,86,42,14,95);cmd_box(p,x-12,79,24,9,95);
            cmd_box(p,x-22,85,44,1,240);cmd_box(p,x-13,78,26,1,240);
            for(int j=0;j<5;j++){
                cmd_box(p,x-17+j*8,91,4,5,c);
                cmd_box(p,x-16+j*8,91,1,5,95);
                cmd_box(p,x-9+j*4,81,2,3,c);
            }
            cmd_box(p,x-1,65,2,14,95);cmd_box(p,x+1,65,12,7,72);
            cmd_box(p,x+1,65,11,3,68);cmd_box(p,x,64,1,1,209);
        }
        cmd_box(p,x-4,107,9,9,95);cmd_box(p,x-3,108,7,7,c);cmd_box(p,x-1,110,3,3,95);
        const char *word=i==3?"포룸":r&&r[2+i]?town_name(ag_id(r[2+i])):i==0?"재의 등대":i==1?"유리 등대":"북쪽 등대";
        int len=cmd_length(word),half=3*(len>20?20:len);
        int a=half<34?43:half+5;
        cmd_box(p,x-a,119,2*a,23,95);
        cmd_box(p,x-a+1,120,2*a-2,21,active?91:94);
        cmd_box(p,x-a,119,2*a,1,c);
        cmd_box(p,x-a,141,2*a,1,lit?240:89);
        cmd_text(p,x-half,124,word,20,lit?209:active?208:80);
    }
}
static void ag_ship(CmdPanel *p,int leg,int dock,int end){
    /* Steam tug on the active leg. Lit windows follow the chosen signal. */
    int x=30+leg*148+(dock?19:0),y=105;
    for(int j=0;j<5;j++)cmd_box(p,x-17+j,y+j,34-2*j,1,j==4?68:95);
    cmd_box(p,x-16,y,32,1,209);
    cmd_box(p,x-11,y-5,20,5,95);cmd_box(p,x+1,y-9,7,5,208);
    cmd_box(p,x-9,y-12,4,8,95);cmd_box(p,x-9,y-12,4,3,68);
    cmd_box(p,x-14,y-15,4,2,88);cmd_box(p,x-18,y-17,3,2,91);
    cmd_box(p,x-3,y-18,1,14,208);cmd_box(p,x-2,y-18,6,3,end==2?88:68);
    for(int i=0;i<4;i++)cmd_box(p,x-8+i*4,y-3,2,1,end==2?91:209);
    cmd_box(p,x-17,y+6,27,1,80);cmd_box(p,x-15,y+8,15,1,88);
}
static void ag_paint(CmdPanel *p,WarRoom *w){
    EXSave *s=w->campaign;
    int state=ag_status(s);
    const unsigned char *r=state>0?AG_ROW(s):0;
    int j=r?r[1]:0,end=r?r[11]:0,slot=state==1?ag_vessel(s):-1;
    const Vessel *v=slot>=0?s->fleet+slot:0;
    const AGScene *a=ag_scenes+(j<6?j:5);
    char buf[144];
    ag_coast(p,r,j/2,end);
    if(r)ag_ship(p,j/2,v!=0||end,end);
    cmd_box(p,12,157,600,25,92);
    cmd_box(p,12,157,3,25,240);
    cmd_box(p,356,162,1,15,88);
    if(r)FMT(buf,"등대 %d / 3     신뢰 %d / 3     암호 %s",j/2,ag_trust(r),ag_cipher(r)?"확보":"미확보");
    else FMT(buf,"잔광 해협   /   연안 구조 작전");
    cmd_text(p,22,163,buf,52,209);
    if(v)FMT(buf,"%d호선 · %s 입항",slot+1,town_name(v->port));
    else FMT(buf,"%s",end?"작전 완료":state==1?ag_order(s):"선택 작전");
    cmd_text(p,368,163,buf,38,v?32:80);
    cmd_box(p,12,189,600,116,95);
    cmd_box(p,13,190,598,30,94);
    coast_frame(p,12,189,600,116,88);
    const char *head,*story,*goal,*log;
    if(state<0){
        head="기록 보호";story="이 저장의 작전 기록을 확인할 수 없습니다.";
        goal="다른 저장에서 진행하세요.";log="기존 기록은 변경되지 않습니다.";
    }else if(!state){
        head="서막   /   해도에서 사라진 불빛";
        story="밤새 화산재가 내렸습니다. 포룸 앞바다로 등대지기의 빈 배 한 척이 떠밀려 옵니다.";
        goal="배에 남은 쪽지에는 세 등대에 불을 켜고 피난선을 포룸까지 이끌어 달라고 적혀 있습니다.";
        log="수락 후 서로 다른 외항 세 곳에 입항해 두 번씩 결정하고 포룸으로 귀항하세요.";
    }else if(end){
        head=ag_gift[end];story=ag_end[end];goal=ag_effect[end];
        log="다음 출항부터 전 선박에 적용됩니다. 이 전역을 저장하면 결말과 보상이 유지됩니다.";
    }else{
        head=j==6?"마지막 신호   /   포룸 등대":a->name;
        story=j==6?"세 등대가 바다 위에 한 줄로 섰습니다. 해군과 피난선이 마지막 신호를 기다립니다.":a->story;
        if(!v)goal=j==6?"세 번째 등대를 켠 뒤 출항한 배가 포룸에 입항해야 합니다.":
            j%2&&port_open(ag_id(r[2+j/2]))?"위 해도에서 점등을 시작한 항구로 돌아오세요.":"P로 항만을 열어 출항한 뒤, 창을 닫고 시간을 보내세요. 아직 들르지 않은 외항에 입항하면 됩니다.";
        else goal=j==6?"세 번째 신호에는 신뢰 2 이상과 등대 암호가 필요합니다.":
            j%2?"등대를 켠 뒤 P를 눌러 다음 목적지로 출항하세요.":
            ag_import(v)?"다른 항구에서 실어 온 상품이 있습니다. 구호 비용이 절반으로 줄었습니다.":"다른 항구에서 상품을 싣고 오면 구호 비용이 절반으로 줄어듭니다.";
        log=!j&&!v?"배가 없으면 P로 항만을 열어 건조하세요. 피난민을 도우면 신뢰가 오릅니다.":j?(r[4+j]==1?ag_scenes[j-1].outA:ag_scenes[j-1].outB):"피난민을 돕고 암호를 얻으면 마지막 신호가 하나 더 열립니다.";
    }
    cmd_text(p,24,200,head,90,209);cmd_text(p,24,224,story,95,208);
    cmd_text(p,24,248,goal,95,80);cmd_box(p,24,269,574,1,91);cmd_text(p,24,280,log,95,32);
    int n=state<0||end?0:!state?1:!v?0:j==6?3:2;
    for(int i=1;i<=n;i++){
        int width=606/n,x=12+(i-1)*width,yes=w->choice==i;
        int lock=i==3&&(!ag_cipher(r)||ag_trust(r)<2);
        ag_button(p,x,314,width-6,62,yes||w->hot==WR_KEYS+i-1,lock?68:yes?209:80);
        FMT(buf,"%d   %s",i,!state?"구조 작전 수락":j==6?ag_signal[i]:i==1?a->a:a->b);
        cmd_text(p,x+13,325,buf,(width-24)/6,yes?209:208);
        if(!state)FMT(buf,"지금 전역의 선박과 자금을 사용합니다. 수락 시 비용 없음");
        else if(j==6)FMT(buf,"%s",lock?"잠김 · 신뢰 2 + 암호":
            i==2&&(s->prefs&PREF_NO_ROAM)?"해적 꺼짐 · 지금은 효과 없음":ag_effect[i]);
        else if(i==2)FMT(buf,"선체 내구 +8 · 최대 100");
        else if(j%2)FMT(buf,"%s",j==5?"선체 내구 +15 · 최대 100":"등대 암호 확보");
        else FMT(buf,"신뢰 +1 · 비용 %d겔더",ag_price(j,v));
        cmd_text(p,x+13,349,buf,(width-24)/6,lock?68:80);
    }
    int stuck=0;
    if(!n){
        for(int i=0;i<3;i++){
            const Vessel *b=s->fleet+i;
            int x=12+i*202;
            if(b->state>=SL_PIRATE)stuck=1;
            cmd_box(p,x,314,196,62,92);
            cmd_box(p,x,314,3,62,b->state>=SL_PIRATE?68:b->type?240:88);
            FMT(buf,"%d호선   %s",i+1,b->type?hulls[b->type].name:"건조 가능");
            cmd_text(p,x+10,325,buf,29,208);
            if(b->type)FMT(buf,"%s · %s",ship_status(b),town_name(b->dest?b->dest:b->port));
            else FMT(buf,"빈 선대");
            cmd_text(p,x+10,349,buf,29,b->state>=SL_PIRATE?68:80);
        }
    }
    cmd_box(p,12,386,600,24,94);
    if(w->choice){
        ag_button(p,12,384,600,28,w->hot==WR_CONFIRM,209);
        FMT(buf,"선택 %d   /   여기를 누르거나 Enter로 확정   ·   Esc 취소",w->choice);
        cmd_text(p,25,392,buf,94,209);
    }else cmd_text(p,22,392,w->glow_note?w->glow_note:end?"결말은 한 번만 선택할 수 있습니다.":n?"번호 또는 카드를 선택하세요. 결정 전에는 취소할 수 있습니다.":stuck?"항해가 멈춘 배가 있습니다. P로 항만을 열어 대응하세요.":"게임 시간이 흐른 뒤 F8에서 L을 눌러 다시 확인하세요.",94,208);
    ag_button(p,12,419,175,33,w->hot==WR_HARBOR,209);
    cmd_text(p,29,429,"P   항만 · 조선소",23,209);
    cmd_text(p,204,429,"L 뒤로    ·    본편 저장 시 함께 기록됩니다.",66,80);
}

static AtlasBox war_box(int key){
    if(key==WR_CLOSE)return (AtlasBox){540,19,76,17};
    if(key>=WR_TODO&&key<WR_KEYS)return (AtlasBox){12,57+(key-WR_TODO)*28,600,26};
    int i=key-WR_KEYS;
    if(i<0||key>=WR_COUNT)return (AtlasBox){0,0,0,0};
    if(key>=WR_FIND)return (AtlasBox){12+(key-WR_FIND)*101,364,95,50};
    int c=i/3;
    return (AtlasBox){18+c%2*304+i%3*96,188+c/2*110,94,58};
}
static int war_hit(const WarRoom *w,int x,int y){
    if(w->help!=1&&x>=114&&x<218&&y>=19&&y<36)return WR_GLOW;
    if(w->help==2){
        if(x>=12&&x<187&&y>=419&&y<452)return WR_HARBOR;
        if(w->choice&&x>=12&&x<612&&y>=384&&y<412)return WR_CONFIRM;
        if(x>=12&&x<612&&y>=314&&y<376){
            int status=ag_status(w->campaign);
            int n=!status?1:status==1&&ag_vessel(w->campaign)>=0?(AG_ROW(w->campaign)[1]==6?3:2):0;
            if(n&&(x-12)%(606/n)<606/n-6)return WR_KEYS+(x-12)/(606/n);
        }
    }
    for(int k=1;k<WR_COUNT;k++){
        if(w->help&&k!=WR_CLOSE)break;
        if(k>=WR_TODO+w->n&&k<WR_KEYS)continue;
        AtlasBox b=war_box(k);
        if(x>=b.x&&y>=b.y&&x<b.x+b.w&&y<b.y+b.h)return k;
    }
    return 0;
}
/* The guide is a page of this window: H opens it, H or Esc returns. */
static void war_finish(WarRoom *w,int key){
    if(w->help==2){
        if(key==WR_CLOSE&&w->choice){w->choice=0;return;}
        if(key==WR_GLOW||key==WR_CLOSE){
            w->help=w->choice=w->hot=0;w->glow_note=0;
            war_rows(w,w->campaign);
            return;
        }
        if(key==WR_HARBOR){w->native[11]=WR_PORT;w->native[10]=0;return;}
        if(key>=WR_KEYS&&key<WR_KEYS+3)ag_choose(w,key-WR_KEYS+1);
        else if((key==WR_TODO||key==WR_CONFIRM)&&w->choice)ag_choose(w,w->choice);
        return;
    }
    if(w->help){if(key==WR_CLOSE||key==WR_BOOK)w->help=0;return;}
    if(key==WR_GLOW||(key>=WR_TODO&&key<WR_TODO+w->n&&w->todo[key-WR_TODO].act==WR_GLOW)){
        w->help=2;w->hot=0;return;
    }
    if(key==WR_HARBOR||key==WR_CONFIRM)return;
    if(key==WR_BOOK){w->help=1;w->hot=0;return;}
    w->native[11]=key;w->native[10]=0;
}
static void TC war_mouse(u32 dialog,u32 event){
    WarRoom *w=(WarRoom*)dialog;
    int key=war_hit(w,(int)V(event),(int)V(event+4));
    u32 flags=V(event+0x14);
    w->hot=key;
    if(flags&2)w->down=key;
    if(flags&4){
        if(key&&key==w->down)war_finish(w,key);
        w->down=0;
    }
}
static int war_key(u32 kb){
    if(((T2)0x406390)(kb,27,1))return WR_CLOSE;
    if(((T2)0x406390)(kb,13,1))return WR_TODO;
    if(((T2)0x406390)(kb,76,1))return WR_GLOW;
    if(((T2)0x406390)(kb,80,1))return WR_HARBOR;
    for(int i=0;war_keys[i];i++)if(((T2)0x406390)(kb,war_keys[i],1))return WR_KEYS+i;
    return 0;
}
static void TC war_tick(u32 dialog){
    WarRoom *w=(WarRoom*)dialog;
    u32 kb=V(0x487f3c);
    if(!kb||!w->native[10]||V(0x4880e0))return;
    int key=war_key(kb);
    if(key)war_finish(w,key);
}
/* Where a command only works in one place, say so on the tile. */
static const char *war_place(const WarRoom *w,int key){
    if(key==WR_SHIPS&&!w->map)return "월드";
    if(key==WR_HQ&&w->here!=1)return "포룸";
    return 0;
}
static void war_tile(CmdPanel *p,const WarRoom *w,int key){
    AtlasBox b=war_box(key);
    int i=key-WR_KEYS,hot=key==w->hot,pressed=hot&&key==w->down;
    int side=key>=WR_FIND?32:40,len=cmd_length(war_label[i]);
    const char *place=war_place(w,key);
    char mark[8]={war_keys[i],0};
    cmd_box(p,b.x,b.y,b.w,b.h,hot?209:88);
    cmd_box(p,b.x+1,b.y+1,b.w-2,b.h-2,pressed?94:hot?89:92);
    cmd_art(p,b.x+(b.w-side)/2,b.y+2,side,side,side==40?tile_pixels[i]:tool_pixels[i-12]);
    cmd_box(p,b.x+3,b.y+3,13,14,hot?209:95);
    cmd_text(p,b.x+7,b.y+4,mark,1,hot?95:209);
    cmd_text(p,b.x+(b.w-6*len)/2,b.y+side+3,war_label[i],len,hot?209:place?80:208);
    if(place)cmd_text(p,b.x+b.w-3-6*cmd_length(place),b.y+4,place,6,145);
    else if(w->badge[key]){
        FMT(mark,"%d",w->badge[key]);
        int n=cmd_length(mark);
        cmd_box(p,b.x+b.w-9-6*n,b.y+3,6*n+6,14,68);
        cmd_text(p,b.x+b.w-6-6*n,b.y+4,mark,n,208);
    }
}
static void war_guide(CmdPanel *p){
    static const char *const rows[][2]={
        {"F8","지휘 상황판 / 도시와 월드맵"},
        {"F7","도시 업무 / 포룸은 연구·파견·무역, 다른 도시는 현지 업무"},
        {"F6","지휘 본부 / 포룸 도시 화면"},
        {"F5","전투 자동 진행"},
        {"F2 F3 F4","전투 속도"},
        {"T","전투 중 전승 전술 / 다시 T로 확정, X로 취소"},
        {"1 - 5","번호가 붙은 줄 선택"},
        {"Enter","상황판 첫 번째 할 일 열기"},
        {"Esc","창 닫기 / 취소"},
        {0,"할 일 줄의 표시"},
        {"긴급","날짜가 지나면 손해를 보는 일"},
        {"정산","받을 보상이나 팔 화물이 있는 일"},
        {"확인","답이나 준비를 기다리는 일"},
        {"진행","지금 진행 중인 의뢰와 본편 목표"},
        {"제안","급한 일이 없을 때 해 볼 만한 일"},
        {0,"버튼 오른쪽 위의 숫자는 처리할 건수, 글자는 그 기능을 쓸 수 있는 화면입니다."}
    };
    static const unsigned char tone[]={68,32,210,80,145};
    cmd_box(p,12,44,600,410,88);cmd_box(p,13,45,598,408,94);
    for(int i=0;i<16;i++){
        int y=56+24*i;
        if(!rows[i][0]){cmd_text(p,26,y,rows[i][1],92,209);continue;}
        if(i%2)cmd_box(p,18,y-5,588,22,92);
        cmd_text(p,26,y,rows[i][0],10,i>9?tone[i-10]:209);
        cmd_text(p,110,y,rows[i][1],78,208);
    }
}
static const char *war_word(int tone){
    return tone==68?"긴급":tone==32?"정산":tone==210?"확인":tone==80?"진행":"제안";
}
static void TC war_paint(u32 dialog){
    static const char *const names[]={"교역 · 선박","제국 · 방어","군단 · 인사","의뢰 · 파견"};
    static const unsigned char symbol[]={PIC_GOLD,PIC_IRON,PIC_OIL};
    static const short right[]={300,400,500};
    WarRoom *w=(WarRoom*)dialog;
    u32 s=V(dialog+0x14);
    if(!s)return;
    ((HudSurface)0x403a70)(s);
    CmdPanel pane={(unsigned char *)V(s+0x50),V(s+0x6c),V(s+0x48),V(s+0x4c),
                   V(s+0x54),V(s+0x58),V(s+0x5c)+1,V(s+0x60)+1,s},*p=&pane;
    if(p->bits&&p->l>=0&&p->t>=0&&p->r<=p->pitch&&p->l<p->r&&p->t<p->b){
        AtlasBox c=war_box(WR_CLOSE);
        int hot=w->hot;
        cmd_box(p,0,18,624,446,95);cmd_box(p,1,19,622,444,99);
        cmd_box(p,2,20,620,442,93);cmd_box(p,3,20,618,17,91);
        cmd_box(p,4,37,616,1,245);
        cmd_text(p,16,22,w->help==1?"조작 안내":"F8 지휘 상황판",14,209);
        if(w->help!=1){
            int light=ag_status(w->campaign)==1?32:209;
            ag_button(p,114,19,104,17,hot==WR_GLOW||w->help==2,light);
            cmd_text(p,124,22,"L 잔광 해협",14,light);
        }
        for(int i=0;i<3;i++){
            cmd_text(p,right[i]+6,22,cmd_resource(i),4,80);
            cmd_number(p,right[i],22,V(resource(i)),209);
        }
        cmd_box(p,c.x,c.y,c.w,c.h,hot==WR_CLOSE?209:88);
        cmd_box(p,c.x+1,c.y+1,c.w-2,c.h-2,hot==WR_CLOSE?89:92);
        cmd_text(p,c.x+14,c.y+3,w->help?"Esc 뒤로":"Esc 닫기",8,hot==WR_CLOSE?209:208);
        if(w->help==2)ag_paint(p,w);
        else if(w->help)war_guide(p);
        else{
            cmd_text(p,16,42,"지금 할 일",10,209);
            cmd_text(p,88,42,"줄을 누르면 바로 열립니다 / Enter 첫 줄",44,80);
            if(w->more){char more[24];FMT(more,"외 %d건",w->more);cmd_text(p,608-6*cmd_length(more),42,more,12,210);}
            for(int i=0;i<w->n;i++){
                const WarTodo *t=w->todo+i;
                AtlasBox b=war_box(WR_TODO+i);
                int on=hot==WR_TODO+i;
                cmd_box(p,b.x,b.y,b.w,b.h,on?209:88);
                cmd_box(p,b.x+1,b.y+1,b.w-2,b.h-2,on?89:94);
                cmd_box(p,b.x,b.y,4,b.h,t->tone);
                cmd_sprite(p,b.x+10,b.y+3,t->icon);
                cmd_text(p,b.x+38,b.y+7,war_word(t->tone),4,t->tone);
                cmd_text(p,b.x+74,b.y+7,t->text,60,on?209:208);
                cmd_text(p,b.x+b.w-46,b.y+7,"열기 >",6,on?209:80);
            }
            for(int i=0;i<4;i++){
                int x=12+i%2*304,y=143+i/2*110;
                cmd_box(p,x,y,296,106,88);cmd_box(p,x+1,y+1,294,104,94);
                cmd_box(p,x+1,y+1,174,40,91);
                cmd_art(p,x+175,y+1,120,40,banner_pixels[i]);
                cmd_text(p,x+8,y+2,names[i],12,209);
                cmd_text(p,x+8,y+15,w->line[i][0],30,208);
                cmd_text(p,x+8,y+28,w->line[i][1],28,208);
            }
            for(int k=WR_KEYS;k<WR_COUNT;k++)war_tile(p,w,k);
            cmd_box(p,12,420,600,36,88);cmd_box(p,13,421,598,34,95);
            if(hot==WR_GLOW){
                cmd_text(p,22,424,"잔광 해협 · 선택 작전",40,209);
                int k=ag_status(w->campaign);
                cmd_text(p,22,439,k==2?ag_effect[ag_bonus(w->campaign)]:k==1?ag_order(w->campaign):"선박으로 세 등대를 잇는 작전입니다. L로 엽니다.",94,208);
            }else if(hot>=WR_KEYS&&hot<WR_COUNT){
                cmd_text(p,22,424,war_label[hot-WR_KEYS],14,209);
                cmd_text(p,22,439,war_tip[hot-WR_KEYS],96,208);
            }else{
                cmd_text(p,22,424,"버튼에 마우스를 올리면 설명이 나옵니다.",60,208);
                cmd_text(p,22,439,"왼쪽 위 글자는 단축키, 오른쪽 위 숫자는 처리할 건수입니다.",80,80);
            }
        }
    }
    ((HudSurface)0x403a90)(s);
}
static const u32 war_table[5]={0x412fc0,PTR(war_paint),PTR(war_tick),PTR(war_mouse),0x413320};

/* Zero means that no window could be created. */
static int war_modal(u32 parent,WarRoom *w){
    typedef void (TC *Create)(u32,u32,int,int);
    typedef int (TC *Modal)(u32);
    u32 dialog=PTR(w),kb=V(0x487f3c);
    int key=0;
    ((CmdTick)0x412f40)(dialog);
    ((Create)0x413080)(dialog,parent,8,8);
    if(V(dialog+0x14)){
        ((CmdRect)0x413700)(dialog,8,8,624,464);
        V(dialog)=PTR(war_table);
        w->hot=w->down=0;
        if(kb)while(war_key(kb));
        key=((Modal)0x413240)(dialog);
        if(key<WR_CLOSE||key>=WR_COUNT)key=WR_CLOSE;
    }
    ((CmdTick)0x412fe0)(dialog);
    return key;
}
static int war_at_forum(u32 parent){
    if(ui_town(parent)&&ui_town(parent)==town(1))return 1;
    message(parent,"포룸 도시 화면에서 이용하는 기능입니다. 포룸 위치를 표시합니다.");
    field_city(parent,1);
    return 0;
}
/* Harbors follow the town's own trade ban. Only the map borrows Forum. */
static void war_port(u32 parent,EXSave *s,int slot){
    u32 t=ui_town(parent);
    if(!t)t=town(1);
    if(trade_destination(t))port_board(parent,s,t,slot);
    else message(parent,"이 도시에서는 항만을 이용할 수 없습니다. 월드맵이나 교역 도시에서 여세요.");
}
static void war_go(u32 parent,EXRuntime *rt,int act,int arg){
    EXSave *s=&rt->save;
    u32 here=ui_town(parent);
    int id;
    sync();
    switch(act){
    case WR_CARGO:{
        u32 a=caravan_army(s,arg),t=a?xb_station(a):0;
        if(!t)break;
        if(here!=t)field_city(parent,V(t+4));
        else exchange_board(parent,s,t,-(arg+1));
        break;
    }
    case WR_TRADE:
        if(trade_destination(here)){commerce_menu(parent,s);break;}
        id=field_pick_city(parent,FIELD_TRADE);
        if(id)field_city(parent,id);
        break;
    case WR_PORT:war_port(parent,s,-1);break;
    case WR_SHIP:war_port(parent,s,arg);break;
    case WR_SHIPS:
        if(V(parent)==0x461954&&V(parent+0x38))field_ships(parent);
        else message(parent,"선박 위치는 월드맵에서 F8을 열어 확인하세요. 선박 상태는 2 항만에서 볼 수 있습니다.");
        break;
    case WR_ATLAS:imperial_atlas(parent,rt);break;
    case WR_DEFEND:atlas_defend(parent,s);break;
    case WR_EMPIRE:guide_empire(parent,rt,war_held(),G(94)==0x43504e31u?G(96)&63u:0);break;
    case WR_BANDS:remnant_menu(parent,rt);break;
    case WR_HQ:if(war_at_forum(parent))command_menu(parent,rt);break;
    case WR_JAIL:guide_recruits(parent,rt);break;
    case WR_TOOLS:guide_tools(parent,rt);break;
    case WR_SETTLE:guide_quests(parent);break;
    case WR_QUESTS:world_contract_menu(parent);break;
    case WR_AWAY:if(arg)exp_status_menu(parent);else expedition_menu(parent);break;
    case WR_FIND:
        id=field_pick_city(parent,FIELD_ALL);
        if(id)field_city(parent,id);
        break;
    case WR_TROOPS:field_troops(parent);break;
    case WR_TOUR:tour_menu(parent);break;
    case WR_CALENDAR:show_calendar(parent,1);break;
    case WR_SAVE:field_save_board(parent);break;
    }
}
/* Same contract as router: zero hands F8 to the native story journal. */
static u32 war_room(u32 parent){
    EXRuntime *rt;
    if(!combat_ready()||!(rt=exp_get(1))||rt->warning)return router(parent);
    WarRoom w;
    memset(&w,0,sizeof(w));
    w.here=ui_town(parent)?V(ui_town(parent)+4):0;
    w.map=V(parent)==0x461954&&V(parent+0x38);
    w.campaign=&rt->save;
    war_refresh(&w,&rt->save);
    int key=war_modal(parent,&w);
    if(!key)return router(parent);
    if(key==WR_STORY)return 0;
    if(key==WR_CLOSE||rt!=exp_get(0))return 1;
    if(key<WR_KEYS){
        if(key<WR_TODO+w.n)war_go(parent,rt,w.todo[key-WR_TODO].act,w.todo[key-WR_TODO].arg);
        if(key<WR_TODO+w.n&&w.todo[key-WR_TODO].act==WR_STORY)return 0;
    }else war_go(parent,rt,key,0);
    return 1;
}
EXPORT u32 SC we_war_room(u32 parent){
    if(!parent||(V(parent)!=0x462738&&V(parent)!=0x461954)||!world())return 1;
    if((G(82)&AUTO_BUSY)||expedition_battle_active())return 1;
    if(V(S_BASE)!=S_MAGIC)sync();
    G(82)|=AUTO_BUSY;
    u32 result=war_room(parent);
    G(82)&=~AUTO_BUSY;
    return result;
}
/* Centre cell of the bottom bar: 286x83 at 212,27. Its object keeps the
   hovered army, building or town at +28 and shows a blank chart when zero. */
static void war_brief(u32 panel,EXSave *s){
    u32 cell=V(panel+0x3c),surface=V(panel+0x14);
    if(!cell||V(cell+0x28)||G(19)||!V(surface+0x14)||!V(surface+0x18))return;
    WarTodo todo[WR_TODOS];
    int n=s?war_todo(s,todo):0;
    if(n>WR_TODOS)n=WR_TODOS;
    ((HudSurface)0x403a70)(surface);
    CmdPanel p={(unsigned char *)V(surface+0x50),V(surface+0x6c),V(surface+0x48)+212,V(surface+0x4c)+27,
                V(surface+0x54),V(surface+0x58),V(surface+0x5c)+1,V(surface+0x60)+1,surface};
    if(p.bits&&p.l>=0&&p.t>=0&&p.r<=p.pitch&&p.l<p.r&&p.t<p.b){
        cmd_text(&p,8,6,"지금 할 일",10,209);
        cmd_text(&p,200,6,"F8 상황판",9,80);
        if(!s){
            cmd_text(&p,8,26,"F8을 눌러 상황판을 여세요.",43,208);
            cmd_text(&p,8,44,"의뢰, 교역, 군단과 저장이 모두 있습니다.",43,208);
        }
        for(int i=0;i<n;i++){
            cmd_box(&p,8,28+18*i,4,8,todo[i].tone);
            cmd_text(&p,18,26+18*i,todo[i].text,43,208);
        }
    }
    ((HudSurface)0x403a90)(surface);
}
