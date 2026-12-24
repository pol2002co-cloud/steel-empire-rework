/* The original modal pump owns input and clipping. This window has no
   child buttons. Coordinates below are relative to the 624 x 464 client. */
#include "imperial_map.h"

enum { AT_CAP, AT_CITY, AT_HOME };
enum { AT_CLOSE=1, AT_TABS, AT_PREV=5, AT_NEXT, AT_ALERT, AT_BANDS, AT_LOG,
       AT_FIRST=10, AT_LAST=13, AT_RECENT, AT_OLDER, AT_MARK=100, AT_DISTRICT=200 };
typedef struct {
    u32 native[15];    /* 412f40 initializes bytes 00..3b */
    EXRuntime *rt;
    int tab,id,hot,down;
    int held,ruled,stable,raids,bands;
    int need[6];
    unsigned char blockers[6][62];
    unsigned char status[72];
    int history;
} Atlas;
typedef struct {int x,y,w,h;} AtlasBox;
static AtlasBox atlas_box(int key){
    if(key==AT_CLOSE)return (AtlasBox){526,19,86,18};
    if(key>=AT_TABS&&key<AT_PREV)return (AtlasBox){12+(key-AT_TABS)*122,40,118,32};
    if(key==AT_PREV||key==AT_NEXT)return (AtlasBox){385+(key-AT_PREV)*116,40,110,32};
    if(key==AT_ALERT||key==AT_BANDS)return (AtlasBox){12+(key-AT_ALERT)*183,405,179,33};
    if(key==AT_LOG)return (AtlasBox){512,84,94,25};
    if(key>=AT_FIRST&&key<=AT_LAST)return (AtlasBox){385,241+(key-AT_FIRST)*50,226,46};
    if(key==AT_RECENT||key==AT_OLDER)return (AtlasBox){385,120+(key-AT_RECENT)*161,226,154};
    return (AtlasBox){0,0,0,0};
}
static int atlas_capital(int id){
    int i=realm_index(id);
    return i>=0&&realms[i].capital==id?i:-1;
}
static int atlas_member(int tab,int id){
    if(tab==AT_CITY)return id>=2&&id<=62;
    if(tab==AT_CAP)return atlas_capital(id)>=0;
    return raid_faction(id)>=0;
}
static int atlas_x(int id){return 14+(road_towns[id][0]%240)*3/2;}
static int atlas_y(int id){return 84+(road_towns[id][0]/240)*10/9;}
static int atlas_held(int i){return G(94)==0x43504e31u&&(G(96)&(1u<<i));}
static int atlas_urgent(EXSave *s){return s->alert_city?s->alert_city:s->fallen;}

static void atlas_refresh(Atlas *a){
    EXSave *s=&a->rt->save;
    char line[128];
    a->held=a->ruled=a->stable=a->raids=a->bands=0;
    for(int i=0;i<NS_COUNT;i++){
        if(s->guards[0][i]&NS_RULE)a->ruled++;
        if(s->guards[0][i]&NS_SETTLED)a->stable++;
    }
    for(int i=0;i<6;i++){
        int state=remnant_status(s,i,line);
        if(state)a->bands++;
        if(state==2)a->raids++;
        a->need[i]=0;
        if(atlas_held(i))a->held++;
        else a->need[i]=guide_blockers(i,a->blockers[i]);
    }
    for(int id=2;id<=71;id++){
        u32 t=town(id);
        int f=raid_faction(id),i=atlas_capital(id),color=146;
        if(!t||(id>62&&f<0)){a->status[id]=0;continue;}
        if(a->tab==AT_CAP&&i>=0)
            color=realm_lock(s,i)?146:(s->guards[0][i]&NS_SETTLED)?32:(s->guards[0][i]&NS_RULE)?210:68;
        else if(f>=0)
            color=atlas_held(f)?32:a->need[f]?146:68;
        else if(!open_district(id))color=(V(t+0x10)&1)?68:146;
        else if(s->militia[id])color=32;
        else if(national_commander(t))color=210;
        if(id==atlas_urgent(s))color=68;
        a->status[id]=color;
    }
}
/* A historical failure is actionable only while it is the current fall.
   Never turn an old report into another battle or a second payout. */
static int atlas_retake(Atlas *a,int row){
    EXSave *s=&a->rt->save;
    int id=a->id;
    if(id<2||id>71||row<0||row>1)return 0;
    const struct DefenseEntry *d=s->defense[id]+row;
    if(!(d->flags&DEF_FELL)||!d->kind)return 0;
    if(row&&(s->defense[id][0].flags&DEF_FELL))return 0;
    int f=raid_faction(id);
    if(f>=0)return d->kind==DEF_HOME&&d->foe==f+1&&!atlas_held(f);
    return (d->kind==DEF_RAID||d->kind==DEF_RETAKE)&&s->fallen==(u32)id&&
           d->foe==s->invader&&(!s->alert_city||s->alert_city==(u32)id);
}
static int atlas_hit(Atlas *a,int x,int y){
    for(int k=1;k<=AT_OLDER;k++){
        if(k>=AT_FIRST&&k<=AT_LAST&&a->history)continue;
        if(k>=AT_RECENT&&(!a->history||!atlas_retake(a,k-AT_RECENT)))continue;
        AtlasBox b=atlas_box(k);
        if(x>=b.x&&y>=b.y&&x<b.x+b.w&&y<b.y+b.h)return k;
    }
    if(x<12||x>=374||y<80||y>398)return 0;
    int nearest=0,range=a->tab==AT_CITY?145:257;
    for(int id=2;id<=71;id++)if(a->status[id]&&atlas_member(a->tab,id)){
        int dx=x-atlas_x(id),dy=y-atlas_y(id);
        if(dx*dx+dy*dy<range){nearest=id;range=dx*dx+dy*dy;}
    }
    if(a->id&&a->tab!=AT_CITY){
        /* A click on the drawn marker belongs to that marker. */
        int mx=nearest?x-atlas_x(nearest):99,my=nearest?y-atlas_y(nearest):99,half=a->tab==AT_CAP?7:4;
        int inside=mx>=-half&&mx<=half&&my>=-half&&my<=half;
        int f=raid_faction(a->id);
        int count=f>=0?a->need[f]:1;
        for(int k=0;k<count;k++){
            int id=f>=0?a->blockers[f][k]:realms[atlas_capital(a->id)].goal;
            int dx=x-atlas_x(id),dy=y-atlas_y(id),d=dx*dx+dy*dy;
            if(id>=2&&a->status[id]&&d<=64&&d<range&&(!inside||(dx>=-3&&dx<=3&&dy>=-3&&dy<=3)))return AT_DISTRICT+id;
        }
    }
    return nearest?nearest+AT_MARK:0;
}
static void atlas_finish(Atlas *a,int result){
    a->native[11]=result;a->native[10]=0;
}
static void atlas_select(Atlas *a,int button){
    if((button==AT_LOG&&a->id)||(button==AT_CLOSE&&a->history)){
        a->history=!a->history;a->hot=0;return;
    }
    if(button==AT_CLOSE){atlas_finish(a,0);return;}
    if(button>=AT_DISTRICT){
        a->id=button-AT_DISTRICT;a->tab=AT_CITY;
        a->hot=0;atlas_refresh(a);
        return;
    }
    if(button>=AT_MARK){
        a->id=button-AT_MARK;
        return;
    }
    if(button==AT_PREV||button==AT_NEXT||(button>=AT_TABS&&button<AT_PREV)){
        int id=a->id,step=button==AT_PREV?-1:1;
        if(button>=AT_TABS&&button<AT_PREV){
            a->tab=button-AT_TABS;
            atlas_refresh(a);
            if(atlas_member(a->tab,id)&&a->status[id])return;
            id=1;
        }
        for(int i=0;i<70;i++){
            id+=step;
            if(id<2)id=71;
            if(id>71)id=2;
            if(a->status[id]&&atlas_member(a->tab,id)){a->id=id;return;}
        }
        a->id=0;
        return;
    }
    if(button==AT_ALERT||button==AT_BANDS||
       (button>=AT_RECENT&&button<=AT_OLDER&&a->history&&atlas_retake(a,button-AT_RECENT))||
       (a->id&&button>=AT_FIRST&&button<=AT_LAST))atlas_finish(a,button);
}
static void TC atlas_mouse(u32 dialog,u32 event){
    Atlas *a=(Atlas*)dialog;
    int key=atlas_hit(a,(int)V(event),(int)V(event+4));
    u32 flags=V(event+0x14);
    a->hot=key;
    if(flags&2)a->down=key;
    if(flags&4){
        int saved=a->down;
        a->down=0;
        if(key&&key==saved)atlas_select(a,key);
    }
}
static void TC atlas_keys(u32 dialog){
    static const unsigned char keys[]={27,37,39,'1','2','3'};
    static const unsigned char actions[]={AT_CLOSE,AT_PREV,AT_NEXT,AT_TABS,AT_TABS+1,AT_TABS+2};
    Atlas *a=(Atlas*)dialog;
    u32 kb=V(0x487f3c);
    if(!kb||!a->native[10]||V(0x4880e0))return;
    for(int i=0;i<6;i++)if(((T2)0x406390)(kb,keys[i],1)){
        a->down=a->hot=0;
        atlas_select(a,actions[i]);
        return;
    }
}
static void atlas_button(CmdPanel *p,Atlas *a,int key,int icon,const char *label,int tone){
    AtlasBox b=atlas_box(key);
    int hot=key==a->hot,pressed=key==a->down;
    int tab=key==AT_TABS+a->tab;
    int x=b.x+pressed,y=b.y+(b.h-12)/2+pressed;
    cmd_box(p,b.x,b.y,b.w,b.h,hot?209:tab?240:88);
    cmd_box(p,b.x+1,b.y+1,b.w-2,b.h-2,pressed?94:hot?89:tab?90:92);
    if(key>=AT_FIRST)cmd_box(p,b.x,b.y,3,b.h,tone);
    if(icon>=0){cmd_sprite(p,x+9,y-4,icon);x+=35;}
    else x+=(b.w-cmd_length(label)*6)/2;
    cmd_text(p,x,y,label,(b.w-(x-b.x)-3)/6,hot||tab?209:208);
}
static void atlas_frame(CmdPanel *p,int x,int y,int color){
    for(int sign=-1;sign<=1;sign+=2){
        for(int t=-1;t<=1;t+=2){
            cmd_box(p,x+sign*10-(sign>0?4:0),y+t*10,5,1,color);
            cmd_box(p,x+sign*10,y+t*10-(t>0?4:0),1,5,color);
        }
    }
}
static void atlas_marker(CmdPanel *p,int x,int y,int tab,int c){
    if(tab==AT_HOME){
        for(int j=-6;j<=6;j++){
            int d=j<0?-j:j;
            cmd_box(p,x-6+d,y+j,13-d*2,1,94);
            if(d<6)cmd_box(p,x-5+d,y+j,11-d*2,1,c);
        }
        cmd_box(p,x-1,y-1,3,3,94);
    }else if(tab==AT_CAP){
        cmd_box(p,x-7,y-7,15,14,94);
        cmd_box(p,x-6,y-2,13,8,c);
        for(int j=-5;j<=5;j+=5)cmd_box(p,x+j-1,y-6,3,6,c);
        cmd_box(p,x-1,y+1,3,5,94);
    }else{
        cmd_box(p,x-4,y-4,9,9,94);
        cmd_box(p,x-3,y-3,7,7,c);
        cmd_box(p,x-1,y-1,3,3,94);
    }
}
static void atlas_landscape(CmdPanel *p,Atlas *a){
    static const unsigned char shade[]={94,88,90,91};
    cmd_box(p,12,79,362,320,88);
    cmd_box(p,13,80,360,318,94);
    const unsigned char *run=atlas_land;
    for(int row=0;row<135;row++){
        int y=84+row*20/9,h=84+(row+1)*20/9-y;
        for(int x=0;x<120;){
            int len=*run>>2,ink=*run++&3;
            if(ink)cmd_box(p,13+x*3,y,len*3,h,shade[ink]);
            x+=len;
        }
    }
    for(int x=24;x<374;x+=18)for(int y=94;y<390;y+=18)cmd_box(p,x,y,1,1,88);
    int focus=a->hot>=AT_DISTRICT?a->hot-AT_DISTRICT:a->hot>AT_MARK?a->hot-AT_MARK:a->id;
    int goal=a->tab==AT_CAP&&a->id?realms[atlas_capital(a->id)].goal:0;
    for(int id=2;id<=71;id++)if(a->status[id]){
        int x=atlas_x(id),y=atlas_y(id);
        if(!atlas_member(a->tab,id))cmd_box(p,x-1,y-1,3,3,85);
        else if(id!=focus)atlas_marker(p,x,y,a->tab,a->status[id]);
    }
    if(goal&&a->status[goal]){
        int x=atlas_x(goal),y=atlas_y(goal);
        cmd_box(p,x-3,y-3,7,7,94);cmd_box(p,x-2,y-2,5,5,210);
    }
    if(a->tab==AT_HOME&&a->id){
        int f=raid_faction(a->id);
        for(int i=0;i<a->need[f];i++){
            int id=a->blockers[f][i];
            cmd_box(p,atlas_x(id)-2,atlas_y(id)-2,5,5,68);
        }
    }
    if(a->id)atlas_frame(p,atlas_x(a->id),atlas_y(a->id),209);
    if(focus){
        int x=atlas_x(focus),y=atlas_y(focus);
        if(a->hot>=AT_DISTRICT)atlas_frame(p,x,y,209);
        else atlas_marker(p,x,y,a->tab,a->status[focus]);
        const char *name=town_name(focus);
        /* Keep names off the city hit targets, even around the capital. */
        cmd_box(p,46,89,164,20,94);
        cmd_text(p,48,94,name,26,focus==a->id?209:208);
    }
    cmd_sprite(p,23,90,PIC_COMPASS);
    const char *legend[3][3]={{"통치 완료","안정화 중","공략 가능"},
                               {"수비대","주둔군","점령 · 위기"},
                               {"점령","공략 가능","해방 필요"}};
    for(int i=0;i<3;i++){
        int y=120+20*i;
        int ink=i==0?32:a->tab==AT_HOME?(i==1?68:146):(i==1?210:68);
        atlas_marker(p,32,y+5,a->tab,ink);
        cmd_text(p,46,y,legend[a->tab][i],14,80);
    }
}
static void atlas_line(CmdPanel *p,int line,const char *value,int color){
    cmd_text(p,396,123+22*line,value,34,color);
}
static void atlas_history(Atlas *a,CmdPanel *p){
    static const char *const events[]={"","침공","탈환전","약탈","본거지 급습","잔당 요격"};
    EXSave *s=&a->rt->save;
    for(int j=0;j<2;j++){
        const struct DefenseEntry *d=s->defense[a->id]+j;
        AtlasBox b=atlas_box(AT_RECENT+j);
        int y=b.y,live=atlas_retake(a,j),hot=live&&a->hot==AT_RECENT+j;
        int tone=live?68:d->flags&DEF_WON?32:145;
        cmd_box(p,b.x,y,b.w,b.h,hot?209:88);
        cmd_box(p,b.x+1,y+1,b.w-2,b.h-2,hot?89:92);
        if(!d->kind||d->kind>DEF_INTERCEPT){
            cmd_text(p,398,y+66,j?"이전 기록이 없습니다":"수비 기록이 없습니다",32,80);
            continue;
        }
        cmd_box(p,b.x,y,3,b.h,tone);
        char text[112];
        const char *result=d->flags&DEF_FELL?(d->kind==DEF_RETAKE?"실패":"함락"):
                           d->flags&DEF_WON?(d->kind==DEF_RETAKE?"탈환":"승리"):d->kind==DEF_LOOT?"피해":"패배";
        FMT(text,"%d.%02d.%02d / %s / %s",d->day/360,d->day/30%12+1,d->day%30+1,events[d->kind],result);
        cmd_text(p,397,y+11,text,34,live?209:tone);
        FMT(text,"적군  %s%s",d->foe&&d->foe<=6?band_name(d->foe-1):"소속 불명",
            d->kind>=DEF_LOOT&&d->foe&&d->foe<=6?(d->foe>=5?" 해적":" 산적"):d->flags&DEF_EXPIRED?" / 기한 종료":"");
        cmd_text(p,397,y+34,text,34,208);
        if(d->levels>>4)FMT(text,"주둔  제%d군단",d->levels>>4);
        else FMT(text,"주둔  %s",d->flags&DEF_UNIT?"전투군단":"없음");
        cmd_text(p,397,y+55,text,34,208);
        FMT(text,"수비  %d > %d단계",d->levels&3,(d->levels>>2)&3);
        cmd_text(p,397,y+76,text,34,208);
        FMT(text,"손실  %d 겔더",d->loss);
        cmd_text(p,397,y+97,text,34,d->loss?68:80);
        if(live&&d->kind==DEF_HOME){
            int n=a->need[d->foe-1];
            if(n)FMT(text,"해방할 도시 %d곳 선택 >",n);
            else FMT(text,"%s / 재공략 >",siege_next(s,d->foe-1));
        }else if(live)FMT(text,s->alert_city?"탈환전 출격 >":"탈환 개시 / 기한 7일 >");
        else FMT(text,d->flags&DEF_FELL?"종료된 작전":"수비 결과");
        if(live)cmd_box(p,394,y+118,208,28,hot?90:91);
        cmd_text(p,400,y+126,text,33,live?209:80);
    }
}
static void atlas_card(Atlas *a,CmdPanel *p){
    EXSave *s=&a->rt->save;
    int id=a->id;
    char text[164];
    cmd_box(p,385,79,226,156,88);cmd_box(p,386,80,224,154,92);
    cmd_box(p,387,81,222,31,91);
    cmd_box(p,387,112,222,1,245);
    u32 t=id?town(id):0;
    if(!t){cmd_text(p,398,91,"선택할 지역 없음",32,208);return;}
    u32 unit=national_commander(t);
    cmd_sprite(p,393,86,a->tab==AT_CAP?PIC_CROWN:a->tab==AT_CITY?PIC_FLAG:PIC_BASE);
    cmd_text(p,420,90,town_name(id),15,209);
    int count=!!s->defense[id][0].kind+!!s->defense[id][1].kind;
    FMT(text,a->history?"작전 복귀":"수비 기록 %d",count);
    atlas_button(p,a,AT_LOG,-1,text,145);
    if(a->history){atlas_history(a,p);return;}
    if(unit)FMT(text,"제%d군단 · %s",V(unit+0x14),(const char *)(V(unit+0x34)+0x18));
    else FMT(text,"전투군단 미주둔");
    atlas_line(p,1,text,unit?208:80);
    if(a->tab==AT_CAP){
        int i=atlas_capital(id),state=s->guards[0][i];
        int goal=realms[i].goal,stage=siege_stage(s,i+6);
        const char *lock=realm_lock(s,i);
        FMT(text,"영주 / %s",lord_name(t));atlas_line(p,0,text,208);
        FMT(text,"%s · %d/3",state&NS_SETTLED?"통치 완료":state&NS_RULE?"안정화 중":siege_next(s,i+6),stage);
        atlas_line(p,2,text,state&NS_SETTLED?32:209);
        if(lock){
            atlas_line(p,3,!s->crown?"제국 선포 필요":i==4?"흑철군 탈환전 필요":i==6?"그락쿠스 사건 진행 중":"본편 사건 진행 중",68);
            atlas_line(p,4,"아래에서 조건 확인",80);
        }else{
            FMT(text,"%s 수비 %d/%d",town_name(goal),s->militia[goal],realms[i].rank);
            atlas_line(p,3,text,208);
            if(state&NS_PAID)FMT(text,"최초 안정화 포상 수령");
            else FMT(text,"안정화 포상 %d만 겔더",realms[i].level);
            atlas_line(p,4,text,80);
        }
        atlas_button(p,a,10,PIC_BATTLE,lock?"공략 조건 확인":state&NS_RULE?"영주 · 통치 현황":!unit?"수도 공략 / 군단 선택":stage==3?"영주 임명":"다음 공성 시작",240);
        atlas_button(p,a,11,PIC_BASE,"목표 도시 수비대 설정",32);
        atlas_button(p,a,12,PIC_FLAG,"수도에 전투군단 파견",145);
        atlas_button(p,a,13,PIC_PERSON,"수도 주둔군 확인",145);
    }else if(a->tab==AT_CITY){
        const char *formations[]={"지역 보병 31명","보병 80명","항공 9기","기갑 7대 · 보병 18명","직접 편성 31명"};
        int rank=s->militia[id],urgent=id==atlas_urgent(s);
        FMT(text,"현지 수비대 %d/3",rank);atlas_line(p,0,text,rank?32:80);
        atlas_line(p,2,rank&&s->tactics[id]<=4?formations[s->tactics[id]]:"수비대 창설 전",208);
        if(urgent&&s->alert_city)FMT(text,"%s %d일 남음",s->fallen?"탈환전":"긴급 방어",s->alert_end>now()?s->alert_end-now():0);
        else if(s->fallen==(u32)id)FMT(text,"함락 · 탈환 필요");
        else if(!open_district(id))FMT(text,"점령 또는 봉쇄 중");
        else FMT(text,"월 순수익 %d 겔더",15000*rank);
        atlas_line(p,3,text,urgent?68:209);
        atlas_line(p,4,!open_district(id)?"안전한 도시에서 증원 가능":!unit?"먼저 전투군단 파견":rank==3?"최대 수비 단계":"편성 변경 비용 10만",80);
        atlas_button(p,a,10,PIC_BASE,rank?"수비대 증원 / 20만":"수비대 창설 / 20만",240);
        atlas_button(p,a,11,PIC_TOOLS,"수비대 편성 변경",32);
        atlas_button(p,a,12,PIC_FLAG,"전투군단 파견",145);
        atlas_button(p,a,13,urgent?PIC_BATTLE:PIC_PERSON,urgent?"긴급 방어 · 탈환전":"주둔군 확인",urgent?68:145);
    }else{
        int i=raid_faction(id),held=atlas_held(i),pact=s->crown&&(s->peace&(1u<<i));
        if(held)FMT(text,pact?"점령 · 협약 수비":"점령 · 수비대 %d/3",s->guard[i]);
        else FMT(text,"%s · %d/3",siege_next(s,i),siege_stage(s,i));
        atlas_line(p,0,text,held?32:209);
        if(held){
            u32 gov=available_governor(s->governor[i]);
            FMT(text,"총독 / %s",gov?(const char*)(gov+0x18):"없음");
            atlas_line(p,2,text,208);
            FMT(text,"월 유지비 %d 겔더",pact?0:30000*s->guard[i]);
        }else{
            FMT(text,"남은 점령 도시 %d곳",a->need[i]);
            atlas_line(p,2,text,a->need[i]?68:32);
            FMT(text,a->need[i]?"해방할 도시부터 출격":"본거지 직접 공략 가능");
        }
        atlas_line(p,3,text,80);
        int state=remnant_status(s,i,text);
        atlas_line(p,4,state?text:pact?"연합전 종전":"잔당 활동 없음",state?68:80);
        atlas_button(p,a,10,PIC_BASE,held?(pact?"협약 수비 현황":"본거지 증원 / 30만"):a->need[i]?"해방할 도시 선택":"본거지 공략",240);
        atlas_button(p,a,11,PIC_PERSON,held?"총독 · 수비대 관리":"본거지 주둔군",145);
        atlas_button(p,a,12,PIC_BATTLE,pact?"연합전 종전 확인":"연합전 / 포룸 출격",68);
        atlas_button(p,a,13,PIC_FLAG,held?"본거지에 군단 파견":"본거지 정보",145);
    }
}
static void TC atlas_paint(u32 dialog){
    Atlas *a=(Atlas*)dialog;
    u32 s=V(dialog+0x14);
    if(!s)return;
    ((HudSurface)0x403a70)(s);
    CmdPanel pane={(unsigned char *)V(s+0x50),V(s+0x6c),V(s+0x48),V(s+0x4c),
                   V(s+0x54),V(s+0x58),V(s+0x5c)+1,V(s+0x60)+1,s},*p=&pane;
    if(p->bits&&p->l>=0&&p->t>=0&&p->r<=p->pitch&&p->l<p->r&&p->t<p->b){
        EXSave *save=&a->rt->save;
        /* Native date and resource HUD is painted last through screen y=25. */
        cmd_box(p,0,18,624,446,95);
        cmd_box(p,1,19,622,444,99);
        cmd_box(p,2,20,620,442,93);
        cmd_box(p,3,20,618,17,91);
        cmd_box(p,4,37,616,1,245);
        cmd_sprite(p,15,18,PIC_CROWN);cmd_text(p,43,22,"제국 작전 지도",14,209);
        char txt[122];
        FMT(txt,"본거지 %d/6   영주 %d/10   안정화 %d/10",a->held,a->ruled,a->stable);
        cmd_text(p,157,22,txt,42,208);
        cmd_number(p,480,22,V(resource(0)),209);cmd_text(p,486,22,"겔더",4,209);
        atlas_button(p,a,AT_CLOSE,-1,a->history?"Esc 복귀":"Esc 닫기",145);
        atlas_button(p,a,AT_TABS,-1,"1 수도 공략",145);
        atlas_button(p,a,AT_TABS+1,-1,"2 도시 수비",145);
        atlas_button(p,a,AT_TABS+2,-1,"3 본거지",145);
        atlas_button(p,a,AT_PREV,-1,"< 이전 지역",145);
        atlas_button(p,a,AT_NEXT,-1,"다음 지역 >",145);
        atlas_landscape(p,a);
        atlas_card(a,p);
        int urgent=atlas_urgent(save);
        if(urgent)FMT(txt,"%s / %s",save->fallen?"탈환":"방어",town_name(urgent));
        else FMT(txt,"긴급 방어 / 평시");
        atlas_button(p,a,AT_ALERT,urgent?PIC_BATTLE:PIC_BASE,txt,urgent?68:145);
        if(a->raids)FMT(txt,"본거지 급습 %d곳",a->raids);
        else FMT(txt,"잔당 추적 / %d곳",a->bands);
        atlas_button(p,a,AT_BANDS,PIC_COMPASS,txt,a->bands?68:145);
        const char *tips[]={"수도 방문은 자유입니다. 점령하려면 전투군단을 주둔시킨 뒤 다음 공성 시작을 누르세요.",
                             "도시를 선택해 전투군단을 파견하세요. 군단이 도착하면 수비대 창설과 편성이 가능합니다.",
                             "마름모는 본거지입니다. 붉은 점을 눌러 점령 도시부터 해방하세요."};
        cmd_text(p,16,445,a->history?"최근 두 건입니다. 함락된 지역은 강조된 행을 눌러 탈환하세요. Esc로 작전에 복귀합니다.":tips[a->tab],98,80);
    }
    ((HudSurface)0x403a90)(s);
}
static const u32 atlas_table[5]={0x412fc0,PTR(atlas_paint),PTR(atlas_keys),PTR(atlas_mouse),0x413320};

static int atlas_modal(u32 parent,Atlas *a){
    u32 dialog=PTR(a),kb=V(0x487f3c);
    typedef void (TC *Create)(u32,u32,int,int);
    typedef int (TC *Modal)(u32);
    ((CmdTick)0x412f40)(dialog);
    ((Create)0x413080)(dialog,parent,8,8);
    int choice=0;
    if(V(dialog+0x14)){
        ((CmdRect)0x413700)(dialog,8,8,624,464);
        V(dialog)=PTR(atlas_table);
        a->hot=a->down=0;
        if(kb)for(int k=0;k<6;k++)((T2)0x406390)(kb,k==0?27:k==1?37:k==2?39:'1'+k-3,1);
        choice=((Modal)0x413240)(dialog);
    }
    ((CmdTick)0x412fe0)(dialog);
    return choice;
}
static void atlas_defend(u32 parent,EXSave *s){
    if(s->fallen&&!s->alert_city){
        char label[112];
        FMT(label,"%s 탈환 개시 / 7일",town_name(s->fallen));
        const char *choices[]={label,"나중에"};
        if(scene_select(parent,81,choices,2)!=0)return;
        if(s->fallen&&!s->alert_city){s->alert_city=s->fallen;s->alert_end=now()+7;}
    }
    if(!s->alert_city){message(parent,"현재 긴급 방어를 요청한 도시가 없습니다.");return;}
    district_defend(parent,s);
}
static void atlas_dispatch(u32 parent,Atlas *a,int action){
    EXRuntime *rt=a->rt;
    EXSave *s=&rt->save;
    if(action==AT_RECENT||action==AT_OLDER){
        if(!a->history||!atlas_retake(a,action-AT_RECENT))return;
        a->history=0;
        if(raid_faction(a->id)<0){
            a->tab=AT_CITY;
            atlas_defend(parent,s);
            return;
        }
        a->tab=AT_HOME;
        action=10; /* Recheck liberation requirements through the current attack route. */
    }
    if(action==AT_ALERT){
        int city=atlas_urgent(s);
        if(city>=2&&city<=62&&town(city)){
            a->tab=AT_CITY;a->id=city;
        }
        atlas_defend(parent,s);
        return;
    }
    if(action==AT_BANDS){remnant_menu(parent,rt);return;}
    int id=a->id;
    u32 t=town(id);
    if(!t||!atlas_member(a->tab,id))return;
    if(a->tab==AT_CAP){
        int i=atlas_capital(id);
        if(action==10)national_council(parent,rt,i);
        if(action==11){a->id=realms[i].goal;a->tab=AT_CITY;}
        if(action==12){
            const char *lock=realm_lock(s,i);
            if(lock)message(parent,lock);else order_city_move(parent,id,1,0,0);
        }
        if(action==13)field_garrison(parent,t);
    }else if(a->tab==AT_CITY){
        if(action==10){
            char line[112];
            if(!open_district(id)){message(parent,"안전한 일반 도시에서 이용하세요.");return;}
            if(!national_commander(t)){message(parent,"전투군단을 먼저 파견하세요.");return;}
            if(s->militia[id]>=3||V(resource(0))<200000){message(parent,"최대 단계 또는 자금 부족");return;}
            FMT(line,"%s / 수비 %d단계 · 20만 지불",town_name(id),s->militia[id]+1);
            const char *check[]={line,"취소"};
            if(scene_select(parent,ART_GARRISON,check,2)==0)district_guard(parent,s,id,0);
        }
        if(action==11){
            if(s->militia[id])district_guard(parent,s,id,2);
            else message(parent,"해당 도시에 먼저 수비대를 창설하세요.");
        }
        if(action==12)order_city_move(parent,id,1,0,0);
        if(action==13){
            if(id==atlas_urgent(s))atlas_defend(parent,s);
            else field_garrison(parent,t);
        }
    }else{
        int f=raid_faction(id),held=atlas_held(f);
        if(action==10){
            if(held){
                if(s->crown&&(s->peace&(1u<<f))){territory_at(parent,s,f,-1);return;}
                const char *pay[]={"본거지 수비 1단계 증원 / 30만 지불","취소"};
                if(scene_select(parent,ART_GARRISON,pay,2)==0)territory_at(parent,s,f,0);
            }else{
                unsigned char ids[62];
                int n=guide_blockers(f,ids);
                if(n)guide_liberation(parent,f,ids,n);
                else order_city_move(parent,id,1,0,0);
            }
        }
        if(action==11){
            if(held)territory_at(parent,s,f,-1);
            else field_garrison(parent,t);
        }
        if(action==12)war_front_at(parent,s,f);
        if(action==13){
            if(held)order_city_move(parent,id,1,0,0);
            else field_destination(parent,id,1);
        }
    }
}
static void imperial_atlas(u32 parent,EXRuntime *rt){
    Atlas a;
    memset(&a,0,sizeof(a));
    a.rt=rt;
    int focus=atlas_urgent(&rt->save);
    if(focus>=2&&focus<=62){a.tab=AT_CITY;a.id=focus;}
    else a.id=realms[0].capital;
    for(;;){
        atlas_refresh(&a);
        if(!a.status[a.id])atlas_select(&a,AT_NEXT);
        int key=atlas_modal(parent,&a);
        if(key<AT_ALERT||key>AT_OLDER||rt!=exp_get(0))return;
        atlas_dispatch(parent,&a,key);
        /* A battle takes the game loop. Do not reopen or draw over its board. */
        if(rt!=exp_get(0)||rt->raid_battle||!combat_ready())return;
        nation_sync(rt);
    }
}
