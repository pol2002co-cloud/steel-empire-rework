/* F8 command board. Every button opens an existing screen, which keeps its
   own prices, confirmations and guards. This file only reads the campaign. */
enum { WR_CLOSE=1, WR_TODO, WR_KEYS=5, WR_TRADE=WR_KEYS, WR_PORT, WR_SHIPS,
       WR_ATLAS, WR_DEFEND, WR_EMPIRE, WR_HQ, WR_JAIL, WR_TOOLS,
       WR_QUESTS, WR_AWAY, WR_STORY, WR_FIND, WR_TROOPS, WR_TOUR, WR_CALENDAR,
       WR_SAVE, WR_BOOK, WR_COUNT,
       /* Reached from a to-do row only. */
       WR_SHIP, WR_SETTLE, WR_CARGO, WR_BANDS };
enum { WR_TODOS=3 };
typedef struct {char text[60];unsigned char act,arg,icon,tone;} WarTodo;
typedef struct {
    u32 native[15];    /* 412f40 initializes bytes 00..3b */
    int hot,down,n;
    WarTodo todo[WR_TODOS];
    int more,help,here,map;
    unsigned char badge[WR_COUNT];
    char line[4][2][60];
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
    if((count=war_runs(s,0))<4){
        FMT(text,"해외 파견 빈자리 %d팀",4-count);
        war_add(list,&n,WR_AWAY,0,PIC_COMPASS,145,text);
    }
    if(!ships)war_add(list,&n,WR_PORT,0,PIC_SHIP,145,"보유 선박 없음 / 항만에서 건조");
    if(!s->crown){
        count=war_held();
        FMT(text,"제국 선포 준비 / 본거지 %d/3",count>3?3:count);
        war_add(list,&n,WR_EMPIRE,0,PIC_CROWN,145,text);
    }else war_add(list,&n,WR_EMPIRE,0,PIC_CROWN,145,"제국 통치 / 다음 수도와 본거지");
    return n;
}
static void war_refresh(WarRoom *w,EXSave *s){
    int state[6]={0},load=0,sea=0,rule=0,calm=0,bands=0,train,make,part=0,hire=0;
    char (*l)[2][60]=w->line;
    w->n=war_todo(s,w->todo);
    if(w->n>WR_TODOS){w->more=w->n-WR_TODOS;w->n=WR_TODOS;}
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
    FMT(l[0][0],"정박%d 항해%d 정지%d 건조%d",state[SL_DOCK],state[SL_SAIL],stopped,state[SL_BUILD]);
    FMT(l[0][1],"화물 군단 %d · 선박 %d",load,sea);
    FMT(l[1][0],"본거지 %d/6 영주 %d/%d 안정 %d",war_held(),rule,NS_COUNT,calm);
    if(s->alert_city||s->fallen)FMT(l[1][1],"%s / %s",s->fallen?"탈환 필요":"긴급 방어",town_name(atlas_urgent(s)));
    else FMT(l[1][1],"방어 평시 / 잔당 %d부대",bands);
    FMT(l[2][0],"예약 훈련%d 기체%d 부품%d",train,make,part);
    FMT(l[2][1],"포로 %d명 · 영입 %d명",soldier_count(s)+hero_count(s)+roaming_count(s),hire);
    FMT(l[3][0],"의뢰 소식%d 진행%d 정산%d",news-war_on_site(),war_quests(2)+war_on_site(),done);
    FMT(l[3][1],"파견 출동%d 정산%d",war_runs(s,1)+war_runs(s,2),back);
    w->badge[WR_PORT]=stopped;
    w->badge[WR_DEFEND]=s->alert_city||s->fallen;
    w->badge[WR_JAIL]=hire;
    w->badge[WR_QUESTS]=news+done;
    w->badge[WR_AWAY]=back;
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
    if(w->help){if(key==WR_CLOSE||key==WR_BOOK)w->help=0;return;}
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
    static const short right[]={346,432,522};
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
        cmd_text(p,16,22,w->help?"조작 안내":"F8 지휘 상황판",14,209);
        for(int i=0;i<3;i++){
            cmd_text(p,right[i]-(i?80:114),22,cmd_resource(i),4,80);
            cmd_number(p,right[i],22,V(resource(i)),209);
        }
        cmd_box(p,c.x,c.y,c.w,c.h,hot==WR_CLOSE?209:88);
        cmd_box(p,c.x+1,c.y+1,c.w-2,c.h-2,hot==WR_CLOSE?89:92);
        cmd_text(p,c.x+14,c.y+3,w->help?"Esc 뒤로":"Esc 닫기",8,hot==WR_CLOSE?209:208);
        if(w->help)war_guide(p);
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
            if(hot>=WR_KEYS){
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
