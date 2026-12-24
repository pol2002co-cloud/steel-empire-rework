/* The mod's private selector has a small private tail. Stock screens, original story
   prompts and shop controls keep their own vtables and native input. */
#include "ui_rows.h"
typedef void (TC *CmdRect)(u32,int,int,int,int);
typedef void (TC *CmdTick)(u32);
enum { GENERIC, NOTEBOOK, GOALS, MANAGEMENT, HEADQUARTERS, FORUM_DESK,
       HEAD_OFFICE, FIELD_TOOLS, EXPLORE, EMPIRE, LIBERATION, CITY_DESK, CONTRACTS, RULE, REALM, EXCHANGE, PRICES, OFFERS, SIEGE, CAPITALS, ROSTER, LISTS };
typedef struct {
    const u32 *actors;int count,army;const char *title;
    EXSave *save;int star_down,changed;
} RosterView;
static void roster_setup(u32,RosterView *,const u32 *);
static int roster_key(u32,u32);

static const char *const cmd_titles[]={
    "명령 선택","본편과 전역 소식","지휘 상황판   /   다음 목표","군단 관리",
    "용병단 본거지","F7   포룸 업무","F6   지휘 본부",
    "지휘 상황판   /   도시와 기록","해외 파견과 유적","제국 선포 조건",
    "본거지 공략   /   해방할 도시","F7   현지 업무","전역 의뢰","제국 통치",
    "영지와 통치","교역소   /   지역 시장","상품 시세   /   한 개당 겔더",
    "추천 판매처   /   현재 시세","공성 작전","수도 공략   /   영주와 수비대"
};
static int cmd_starts(const char *text,const char *key){
    while(*key)if(*key++!=*text++)return 0;
    return 1;
}
static int cmd_find(const char *text,const char *key){
    while(*text){
        if(cmd_starts(text,key))return 1;
        text+=((unsigned char)*text>=128 && text[1])?2:1;
    }
    return 0;
}
/* A new/unknown dialog is always mouse-only. Only navigation lists gain
   number keys. Never use a partial match on a price or confirmation row. */
static int cmd_menu(const char **row,int n){
    if(n==5){
        if(cmd_starts(row[0],"본편 사건 /")&&cmd_starts(row[4],"다음 목표 /"))return NOTEBOOK;
        if(cmd_starts(row[2],"포로 영입")&&cmd_starts(row[3],"전투·연구"))return GOALS;
        if(cmd_starts(row[0],"자동 전투 /")&&cmd_starts(row[3],"정비창 기체"))return MANAGEMENT;
        if(cmd_find(row[3],"용병단 ·")&&row[0][0]=='[')return HEADQUARTERS;
        if(cmd_starts(row[4],"F6 지휘 본부")&&cmd_starts(row[1],"해외 파견"))return FORUM_DESK;
        if(cmd_starts(row[4],"설정 / 주간 자동 저장")&&cmd_starts(row[0],"훈련"))return HEAD_OFFICE;
        if(cmd_starts(row[0],"도시/주둔군")&&cmd_starts(row[3],"저장/"))return FIELD_TOOLS;
        if(cmd_starts(row[0],"교역소 /")&&cmd_starts(row[3],"현지 전차"))return CITY_DESK;
        if(cmd_starts(row[0],"상품 매입 /")&&cmd_starts(row[3],"화물 장부 /"))return EXCHANGE;
        if(cmd_starts(row[1],"연합 전선 /")&&cmd_starts(row[3],"수도 공략 /"))return REALM;
        if(cmd_starts(row[3],"전체 ")&&cmd_starts(row[4],"닫기 / 의뢰"))return CONTRACTS;
    }
    if(n==5&&cmd_starts(row[0],"본거지 ")&&cmd_starts(row[2],"선포 회의")&&cmd_starts(row[3],"선포 조건 "))return EMPIRE;
    if(n==5&&cmd_starts(row[0],"본거지 /")&&cmd_starts(row[3],"다음 통치 목표 /"))return RULE;
    if(n>=4&&cmd_starts(row[0],"파견 보내기")&&cmd_starts(row[2],"유적/"))return EXPLORE;
    if(n>=2&&cmd_starts(row[0],"해방 /")&&cmd_starts(row[n-1],"본거지 목록"))return LIBERATION;
    if(n>=2&&cmd_find(row[0]," · 매각 ")&&cmd_starts(row[n-1],"닫기"))return PRICES;
    if(n>=2&&cmd_starts(row[n-2],"직접 선택 /")&&cmd_starts(row[n-1],"닫기"))return OFFERS;
    if(n==3&&cmd_find(row[0],"단계 ")&&cmd_find(row[0],"Lv"))return SIEGE;
    if(n>=3&&cmd_starts(row[n-2],"다음 국가 ")&&cmd_starts(row[n-1],"닫기"))return CAPITALS;
    if(n==5&&cmd_starts(row[3],"다음 페이지")&&cmd_starts(row[4],"닫기 - 게임으로"))return LISTS;
    /* Only place, ship and garrison finders end with a bare "뒤로". */
    if(n>=2&&cmd_starts(row[n-1],"뒤로")&&!row[n-1][4])return LISTS;
    return GENERIC;
}
static int cmd_icon(int page,int i,const char *text){
    static const unsigned char icons[][5]={
        {0},{PIC_BOOK,PIC_ORDER,PIC_MAP,PIC_SHIP,PIC_FLAG},
        {PIC_ORDER,PIC_CROWN,PIC_PERSON,PIC_TOOLS,PIC_BACK},
        {PIC_BATTLE,PIC_LAB,PIC_BASE,PIC_TOOLS,PIC_BACK},{0},
        {PIC_LAB,PIC_SHIP,PIC_GOLD,PIC_BATTLE,PIC_FLAG},
        {PIC_PERSON,PIC_TOOLS,PIC_PERSON,PIC_BATTLE,PIC_SAVE},
        {PIC_MAP,PIC_PERSON,PIC_BOOK,PIC_SAVE,PIC_BACK},
        {PIC_SHIP,PIC_COMPASS,PIC_BOOK,PIC_BACK,PIC_BATTLE},
        {PIC_BASE,PIC_FLAG,PIC_CROWN,PIC_BOOK,PIC_BACK},{0},
        {PIC_GOLD,PIC_SHIP,PIC_BACK,PIC_TOOLS,PIC_BATTLE},
        {PIC_ORDER,PIC_ORDER,PIC_ORDER,PIC_BOOK,PIC_BACK},
        {PIC_BASE,PIC_BATTLE,PIC_CROWN,PIC_ORDER,PIC_BACK},
        {PIC_CROWN,PIC_BATTLE,PIC_GOLD,PIC_BASE,PIC_BACK},
        {PIC_GOLD,PIC_SHIP,PIC_MAP,PIC_BOOK,PIC_TOOLS},{0},{0},
        {PIC_BATTLE,PIC_BACK,PIC_ORDER,0,0}
    };
    if(page==CAPITALS){
        if(cmd_starts(text,"닫기"))return PIC_BACK;
        if(cmd_starts(text,"다음 국가"))return PIC_NEXT;
        if(cmd_find(text,"대기")||cmd_find(text,"선포 필요"))return PIC_LOCK;
        if(cmd_find(text,"통치 완료"))return PIC_OK;
        return cmd_find(text," 수비 ")?PIC_BASE:PIC_BATTLE;
    }
    if(page==PRICES||page==OFFERS){
        if(cmd_starts(text,"닫기"))return PIC_BACK;
        if(cmd_starts(text,"다음"))return PIC_NEXT;
        if(cmd_starts(text,"직접 선택"))return PIC_MAP;
        return page==PRICES?PIC_GOLD:PIC_SHIP;
    }
    if(page==LIBERATION&&cmd_starts(text,"본거지 목록"))return PIC_BACK;
    if(page && page!=HEADQUARTERS && page!=LIBERATION && page!=LISTS)return icons[page][i];
    static const struct {const char *word; unsigned char pic;} words[]={
        {"[점령]",PIC_OK},{"[공격 가능]",PIC_BATTLE},{"[해방 필요",PIC_LOCK},
        {"닫기",PIC_BACK},{"취소",PIC_BACK},{"보류",PIC_BACK},{"뒤로",PIC_BACK},
        {"목록으로",PIC_BACK},{"다음",PIC_NEXT},{"이전",PIC_BACK},{"첫 도시",PIC_BACK},
        {"해방",PIC_FLAG},{"지휘관",PIC_PERSON},{"포로",PIC_PERSON},{"영입",PIC_PERSON},
        {"연구",PIC_LAB},{"설계도",PIC_BOOK},{"정비",PIC_TOOLS},{"생산",PIC_TOOLS},
        {"훈련",PIC_PERSON},{"전투",PIC_BATTLE},{"출격",PIC_BATTLE},{"수비",PIC_BASE},
        {"도시",PIC_MAP},{"위치",PIC_MAP},{"이동",PIC_MAP},{"파견",PIC_SHIP},
        {"정산",PIC_GOLD},{"보상",PIC_GOLD},{"무역",PIC_GOLD},{"저장",PIC_SAVE},
        {"제국",PIC_CROWN},{"의뢰",PIC_ORDER},{"기록",PIC_BOOK},{"조건",PIC_BOOK}};
    for(unsigned k=0;k<sizeof(words)/sizeof(*words);k++)if(cmd_find(text,words[k].word))return words[k].pic;
    return PIC_COMPASS;
}
/* Row that leaves an unnumbered dialog. -1 when none says so plainly. */
static int cmd_exit(u32 dialog){
    static const char *const words[]={"닫기","취소","뒤로","나중에","보류","돌아가기"};
    u32 head=V(dialog+0x34),node=head?V(head):0;
    int found=-1;
    for(int i=0;node&&node!=head&&i<5;i++,node=V(node)){
        u32 b=V(node+8);
        if(!b||!V(b+0x34))return -1;
        for(unsigned k=0;k<sizeof(words)/sizeof(*words);k++)if(cmd_starts((const char *)V(b+0x34),words[k]))found=i;
    }
    return found;
}
static void TC cmd_update(u32 dialog){
    u32 keys=V(0x487f3c);
    if(V(dialog+0x40)==ROSTER&&keys&&!V(0x4880e0)&&roster_key(dialog,keys))return;
    int page=V(dialog+0x40);
    if(page&&page!=SIEGE&&page!=LISTS&&keys&&!V(0x4880e0)&&((T2)0x406390)(keys,27,1)){
        V(dialog+0x2c)=(u32)-1;V(dialog+0x28)=0;return;
    }
    if((!page||page==LISTS)&&keys&&!V(0x4880e0)){
        int leave=cmd_exit(dialog);
        if(leave>=0&&((T2)0x406390)(keys,27,1)){V(dialog+0x2c)=leave;V(dialog+0x28)=0;return;}
    }
    ((CmdTick)0x413bf0)(dialog);
}
EXPORT void SC we_command_draw(u32 dialog);
static void TC cmd_paint(u32 dialog){we_command_draw(dialog);}
static const u32 cmd_table[]={0x412fc0,PTR(cmd_paint),PTR(cmd_update),0x4017b0,0x413320};
/* Use the same child list as the native paint pass at 413c20. */
static const u32 atlas_table[5];
static const u32 war_table[5];
static int cmd_present(u32 parent){
    u32 head=V(parent+0x20);
    if(!head)return 0;
    for(u32 node=V(head);node&&node!=head;node=V(node)){
        u32 child=V(node+8);
        if(child&&(V(child)==PTR(cmd_table)||V(child)==PTR(atlas_table)||V(child)==PTR(exchange_table)||V(child)==PTR(war_table)))return 1;
    }
    return 0;
}
static int cmd_wings(int page){
    return page==NOTEBOOK||page==GOALS||page==EMPIRE||page==HEADQUARTERS||
           page==LIBERATION||page==HEAD_OFFICE||page==FORUM_DESK||page==RULE||page==REALM||page==EXCHANGE;
}

EXPORT void SC we_command_setup(u32 dialog){
    u32 head=V(dialog+0x34),count=V(dialog+0x38);
    if(!head||count<1||count>5||!V(dialog+0x14))return;
    u32 b[5],node=V(head);const char *row[5];
    for(unsigned i=0;i<count;i++){
        if(!node||node==head||!(b[i]=V(node+8))||!V(b[i]+0x34))return;
        row[i]=(const char *)V(b[i]+0x34);node=V(node);
    }
    EXRuntime *runtime=MAIN_HWND&&world()?exp_get(0):0;
    RosterView *view=runtime?(RosterView *)runtime->roster:0;
    if(view&&view->count==(int)count){roster_setup(dialog,view,b);return;}
    int page=cmd_menu(row,count);
    V(dialog+0x40)=page;
    const char *title=cmd_titles[page==LISTS?GENERIC:page];
    if(page==LISTS)title=cmd_starts(row[count-1],"닫기")?"본편 사건":
        cmd_starts(row[0],"아군 주둔")?"주둔군 찾기":cmd_starts(row[0],"군단/지휘관")?"주둔군과 지휘관":
        cmd_find(row[0],"호선 /")?"내 선박 찾기":"도시 찾기";
    if(!page){
        if(cmd_starts(row[0],"이 군단을 이동"))title="이동 명령 확인";
        else if(cmd_starts(row[0],"주둔군/"))title="도시 정보와 군단 이동";
        else if(cmd_starts(row[0],"파견대 "))title="파견 현황";
        else if(cmd_starts(row[0],"이전 계약 /"))title="화물 장부   /   이전 계약";
        else if(cmd_find(row[0],"개 / 매입액 ")||cmd_find(row[0],"개 / 대금 "))title="수량 선택   /   결제 전 확인";
        else if(cmd_starts(row[0],"매입 ")||cmd_starts(row[0],"매각 "))title="거래 확정   /   상품과 금액 확인";
        else if(cmd_starts(row[0],"납품 확정"))title="포룸 정비창   /   납품 확인";
        else if(count==2&&cmd_starts(row[1],"나중에 / 공성"))title="공성 승리   /   다음 작전";
        else if(cmd_starts(row[0],"포룸에 영입"))title="감옥   /   계약과 석방";
        else if(cmd_starts(row[0],"관청 업무"))title="관청";
        else if(cmd_starts(row[0],"제국 현황")||cmd_starts(row[0],"제국 선포"))title="영지와 통치";
        else if(cmd_starts(row[0],"99레벨 전승"))title="전승 훈련";
        else if(count>1&&cmd_starts(row[1],"전술 변경"))title="전승 완료 / 전술과 특성";
        else if(cmd_starts(row[0],"협공 표식")||cmd_starts(row[0],"긴급 장전"))title="전투 전술 / 전투당 1회";
        else if(cmd_starts(row[0],"관측 사격")||cmd_starts(row[0],"예비 장갑"))title="전승 특성 / 자동 발동";
        else if(cmd_starts(row[0],"잔당"))title="잔당 추적 / 긴급 방어";
        else if(cmd_starts(row[0],"전승 훈련"))title="전승과 영입";
        else if(cmd_starts(row[0],"감옥 /"))title="포룸   /   인사";
    }
    V(dialog+0x3c)=PTR(title);
    int wings=cmd_wings(page)?207:0;
    if(wings){
        unsigned char *states=(unsigned char *)(dialog+0x44),ids[62];
        u32 mask=G(94)==0x43504e31u?G(96):0;
        for(int j=0;j<6;j++)
            states[j]=(mask&(1u<<j))?255:!town(raid_homes[j])?254:guide_blockers(j,ids);
    }
    ((CmdRect)0x413700)(dialog,64,244-wings,512,51+33*count+wings);
    u32 keys=V(0x487f3c);
    if(page!=SIEGE&&keys)((T2)0x406390)(keys,27,1);
    for(unsigned i=0;i<count;i++){
        ((CmdRect)0x413700)(b[i],12,30+33*i+wings,488,32);
        if(page&&page!=SIEGE&&keys){
            ((T2)0x406390)(keys,'1'+i,1);
            V(b[i]+0x38)='1'+i;
        }
    }
    V(dialog)=PTR(cmd_table);
}

typedef struct {unsigned char *bits;int pitch,x,y,l,t,r,b;u32 surface;} CmdPanel;
static void cmd_box(CmdPanel *p,int x,int y,int w,int h,int color){
    x+=p->x;y+=p->y;
    int r=x+w,b=y+h;
    if(x<p->l)x=p->l;if(y<p->t)y=p->t;
    if(r>p->r)r=p->r;if(b>p->b)b=p->b;
    if(r<=x)return;
    for(;y<b;y++)memset(p->bits+y*p->pitch+x,color,r-x);
}
static void cmd_text(CmdPanel *p,int x,int y,const char *s,int n,int color){
    /* Small raster batches fit the original native HUD font mask. */
    char part[29];
    while(n>0&&*s){
        int k=0;
        while(k<n&&s[k]){
            int step=(unsigned char)s[k]>=128?2:1;
            if(step==2&&cmd_starts(s+k,"·"))break;
            if(k+step>28||k+step>n||(step==2&&!s[k+1]))break;
            k+=step;
        }
        if(!k){
            if(n<2||!cmd_starts(s,"·"))break;
            cmd_box(p,x+5,y+5,2,2,color);x+=12;s+=2;n-=2;continue;
        }
        memcpy(part,s,k);part[k]=0;
        hud_line(p->surface,p->x+x,p->y+y,part,color);
        s+=k;x+=6*k;n-=k;
    }
}
static int cmd_length(const char *s){int n=0;while(s[n])n++;return n;}
static void cmd_sprite(CmdPanel *p,int x,int y,int icon){
    const unsigned char *src=cmd_icons[icon];
    for(int j=0;j<20;j++)for(int k=0;k<20;k++){
        int ink=src[20*j+k];if(ink)cmd_box(p,x+k,y+j,1,1,ink);
    }
}
static void cmd_art(CmdPanel *p,int x,int y,int w,int h,const unsigned char *src){
    for(int j=0;j<h;j++)for(int k=0;k<w;k++){
        int ink=src[w*j+k];if(ink)cmd_box(p,x+k,y+j,1,1,ink);
    }
}
static void cmd_caption(CmdPanel *p,int x,int y,const char *text,int hot){
    int len=cmd_length(text),slash=0,split=0;
    for(int k=0;k<len&&k<65;){
        if(text[k]==' '){
            split=k;
            if(k>0&&text[k+1]=='/'&&text[k+2]==' '&&!slash)slash=k;
        }
        k+=(unsigned char)text[k]>=128?2:1;
        if(k<=65&&k>=64&&!split)split=k;
    }
    if(len>65){
        int start=split+(text[split]==' ');
        cmd_text(p,x,y+3,text,split,208);
        cmd_text(p,x,y+17,text+start,65,144);
        return;
    }
    if(slash && len<=62){
        cmd_text(p,x,y+10,text,slash,hot?209:208);
        int right=465-(len-slash-3)*6;
        cmd_text(p,right,y+10,text+slash+3,len-slash-3,hot?208:80);
    }else cmd_text(p,x,y+10,text,len,hot?209:208);
}
static const char *cmd_hint(int page,int index){
    static const char *const help[][5]={
        {0},
        {"현재 단계와 발동 조건, 분기 기록 확인","의뢰를 수락하거나 완료 보상 정산",
         "주둔군·시세·지도 위치, 순회 공연과 저장","파견대 편성, 귀환 현황과 설계도 제작",
         "본거지 해방, 선포 회의, 주점 영입과 군사 연구"},
        {"정산 가능한 의뢰부터 확인","해방할 도시를 찾거나 제국 통치 목표 확인",
         "감옥 계약과 석방, 주점 영입 기한 확인","포룸에서 연구·생산·정비 바로 실행","작전 종료"},
        {"F5 자동 진행과 F2·F3·F4 속도 안내","포룸에서 군사 연구와 자동 연구 관리",
         "훈련과 기체·부품 생산 예약","미배치 기체를 골라 강화","작전 종료"}
    };
    if(index>=0&&page>=1&&page<=3)return help[page][index];
    if(page==HEADQUARTERS)return "해방 필요를 고르면 남은 도시와 출격 경로가 열립니다.";
    if(page==REALM){
        static const char *const clues[]={"본거지 3곳 · 포룸 정부청사 · 500만 겔더","연합군을 격파하고 전리품을 확보하세요.","원하는 군단을 골라 전리품을 전달하세요.","수도에 전투군단을 주둔시킨 뒤 제국 지도에서 공성을 시작하세요.","통치 화면을 닫습니다."};
        return index<0?"4 수도 공략에서 다음 목표와 남은 공성을 확인하세요.":clues[index];
    }
    if(page==EXCHANGE){
        static const char *const tips[]={"주둔 군단을 고른 후 상품과 수량을 선택하세요.","화물을 실은 군단이 도착한 도시에서 판매하세요.","상품을 고르면 판매처와 예상 차익을 볼 수 있습니다.","군단별 화물과 판매처를 확인하세요."};
        return index>=0&&index<4?tips[index]:"산지에서 매입하고 수요가 높은 도시에 운송하세요.";
    }
    if(page==OFFERS)return "개당 예상 차익입니다. 도착한 날의 가격으로 거래합니다.";
    if(page==PRICES)return "산지는 저렴하고 수요지는 비쌉니다. 시세는 매주 바뀝니다.";
    if(page==SIEGE)return "외곽 방어선 · 성문 · 최종 수비대 순으로 돌파하세요.";
    if(page==CAPITALS)return "수도를 고르면 출격과 영주 임명 조건을 확인할 수 있습니다.";
    if(page==RULE)return "2 제국 지도에서 공격·수비를 직접 지휘하세요.";
    if(page==EMPIRE)return "본거지 3곳 · 포룸 정부청사 · 500만 겔더";
    if(page==LIBERATION)return "모두 해방하면 본거지 공격 가능 · 도시를 골라 군단 지정";
    if(page==FORUM_DESK)return "포룸에서 연구·교역·원정·전선을 관리합니다.";
    if(page==HEAD_OFFICE)return "훈련과 생산 예약, 포로 계약, 방어전과 자동 저장 설정";
    if(page==NOTEBOOK)return "항목 위에 마우스를 올리면 세부 기능을 볼 수 있습니다.";
    return page?"행을 클릭하거나 번호키로 선택하세요.":"원하는 항목을 클릭하세요.";
}

static void cmd_number(CmdPanel *p,int right,int y,u32 value,int color){
    char buffer[16];int n=15,digits=0;buffer[n]=0;
    do{
        if(digits&&digits%3==0)buffer[--n]=',';
        buffer[--n]='0'+value%10;value/=10;digits++;
    }while(value);
    cmd_text(p,right-(15-n)*6,y,buffer+n,15-n,color);
}
static __attribute__((noinline)) const char *cmd_resource(int i){
    static const char *const names[]={"겔더","철","석유"};
    return names[i];
}
static void cmd_status(CmdPanel *p,const unsigned char *state,u32 market){
    static const char *const names[]={"블랙파워","화이트저스","블랙크로우","아이언메이스","레이크데빌","볼라이트닝"};
    
    static const unsigned char symbol[]={PIC_GOLD,PIC_IRON,PIC_OIL};
    int held=0;
    for(int side=0;side<2;side++){
        int x=side?384:0,w=side?128:118;
        cmd_box(p,x,4,w,195,95);cmd_box(p,x+1,5,w-2,193,98);cmd_box(p,x+2,6,w-4,191,93);
        cmd_box(p,x+3,7,w-6,23,91);cmd_box(p,x+4,30,w-8,1,244);
        cmd_text(p,x+10,13,side?(market?"상품 / 매입가":"본거지 / 남은 도시"):"보유 자원",18,209);
    }
    for(int i=0;i<3;i++){
        int y=36+39*i;
        cmd_sprite(p,8,y,symbol[i]);
        cmd_text(p,34,y+4,cmd_resource(i),8,80);
        cmd_number(p,107,y+19,V(resource(i)),208);
        cmd_box(p,8,y+35,102,1,91);
    }
    cmd_number(p,25,159,calendar_month(),209);cmd_text(p,27,159,"월",2,209);
    cmd_text(p,10,178,month_name(month_event()),16,208);
    if(market){
        EXRuntime *rt=exp_get(0);
        if(!rt)return;
        int row=0;
        for(int i=0;i<GOODS&&row<8;i++){
            int g=(i+TRADE_BASE)%GOODS;
            if(!market_stock(market,g))continue;
            int y=37+row*20;
            int color=market_producer(market,g)?32:market_buyer(market,g)?210:208;
            if(!(row++&1))cmd_box(p,387,y-3,122,18,92);
            cmd_box(p,390,y+2,2,8,color);
            cmd_text(p,395,y,wares[g].name,10,color);
            cmd_number(p,504,y,quotation(&rt->save,market,g,1)*100,208);
        }
        return;
    }
    for(int i=0;i<6;i++){
        int y=37+22*i;
        int v=state[i],color=v==255?32:v==254?146:v==0?210:68;
        if(v==255)held++;
        if(i%2==0)cmd_box(p,387,y-3,122,19,92);
        cmd_box(p,391,y+3,2,10,145);cmd_box(p,393,y+3,5,5,color);
        cmd_text(p,402,y,names[i],12,208);
        if(v>0&&v<=62){
            cmd_number(p,490,y,v,color);cmd_text(p,492,y,"곳",2,color);
        }else cmd_text(p,481,y,v==255?"점령":v==254?"--":"공략",4,color);
    }
    cmd_box(p,390,168,116,1,88);
    cmd_text(p,391,177,"점령",4,80);cmd_number(p,429,177,held,209);
    for(int i=0;i<6;i++)cmd_box(p,435+12*i,180,10,6,state[i]==255?32:88);
}
static void roster_draw(CmdPanel *,RosterView *,u32);
EXPORT void SC we_command_draw(u32 dialog){
    u32 s=V(dialog+0x14),head=V(dialog+0x34),n=V(dialog+0x38),page=V(dialog+0x40);
    if(!s||!head||!n||n>5||page>LISTS)return;
    const char *title=(const char *)V(dialog+0x3c);
    int height=51+33*n;
    ((HudSurface)0x403a70)(s);
    CmdPanel pane={(unsigned char *)V(s+0x50),V(s+0x6c),V(s+0x48),V(s+0x4c),
        V(s+0x54),V(s+0x58),V(s+0x5c)+1,V(s+0x60)+1,s},*p=&pane;
    if(p->bits&&p->l>=0&&p->t>=0&&p->r<=p->pitch&&p->l<p->r&&p->t<p->b){
        if(page==ROSTER){roster_draw(p,(RosterView *)V(dialog+0x44),head);((HudSurface)0x403a90)(s);return;}
        if(cmd_wings(page)){cmd_status(p,(const unsigned char *)(dialog+0x44),page==EXCHANGE?ui_town(V(dialog+0x18)):0);p->y+=207;}
        cmd_box(p,0,0,512,height,95);
        cmd_box(p,1,1,510,height-2,99);
        cmd_box(p,2,2,508,height-4,93);
        cmd_box(p,3,3,506,23,91);
        cmd_box(p,4,4,504,1,88);
        cmd_box(p,4,26,504,1,245);
        for(int corner=0;corner<4;corner++){
            int x=corner&1?503:5,y=corner&2?height-9:5;
            cmd_box(p,x-1,y-1,6,6,95);cmd_box(p,x,y,4,4,246);
            cmd_box(p,x,y,3,2,240);cmd_box(p,x,y,1,1,209);
        }
        cmd_text(p,18,9,title,48,209);
        if(page&&page!=SIEGE){
            char keys[]="1 - 5  선택     Esc  닫기";keys[4]='0'+n;
            cmd_text(p,488-cmd_length(keys)*6,9,keys,32,208);
        }else if(!page&&cmd_exit(dialog)>=0)cmd_text(p,434,9,"Esc  닫기",9,208);
        u32 node=V(head);int hover=-1;
        for(unsigned i=0;i<n&&node&&node!=head;i++,node=V(node)){
            u32 button=V(node+8);if(!button||!V(button+0x34))continue;
            const char *text=(const char *)V(button+0x34);
            int y=30+33*i,pressed=V(button+0x40)!=0,hot=pressed||V(button+0x3c);
            if(hot)hover=i;
            int icon=cmd_icon(page,i,text);
            int accent=(icon==PIC_LOCK||(text[0]=='['&&page==HEAD_OFFICE))?68:icon==PIC_OK?32:240;
            cmd_box(p,12,y,488,32,pressed?245:hot?210:91);
            cmd_box(p,13,y+1,486,30,pressed?94:hot?89:i%2?92:93);
            cmd_box(p,12,y,3,32,hot?210:accent);
            cmd_box(p,16,y+1,27,30,hot?91:94);
            if(page&&page!=SIEGE){
                char digit[]="1";digit[0]+=i;
                cmd_text(p,26,y+10,digit,1,hot?209:240);
            }else cmd_box(p,27,y+14,4,4,accent);
            int yy=y+pressed;
            cmd_sprite(p,50+pressed,yy+6,icon);
            cmd_caption(p,82+pressed,yy,text,hot);
            if(page==EMPIRE&&i==0&&cmd_starts(text,"본거지 ")){
                int filled=text[7]-'0';
                for(int j=0;j<3;j++)cmd_box(p,388+25*j,yy+13,21,6,j<filled?210:88);
            }
            for(int a=0;a<5;a++){
                cmd_box(p,480+a,yy+11+a,2,2,hot?209:145);
                cmd_box(p,480+a,yy+19-a,2,2,hot?209:145);
            }
        }
        cmd_text(p,19,height-18,cmd_hint(page,hover),78,80);
    }
    ((HudSurface)0x403a90)(s);
}
