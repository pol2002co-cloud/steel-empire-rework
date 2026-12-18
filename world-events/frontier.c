/* Each company has one settlement, independent of the active boss. */
typedef struct {u32 inn,route,reward,fee;} Company;
static const Company companies[]={
 {25,26,50000,100000},{26,27,100000,180000},
 {27,25,200000,300000},{20,41,350000,500000},
 {41,52,500000,750000},{52,20,750000,1000000},
 {40,41,1000000,1500000},{27,52,1500000,3000000}
};
static u32 company_site(int i){
 return (now()/30+i)%2?companies[i].route:companies[i].inn;
}
static u32 guest_row(int i){
 u32 db=V(0x4880e8),id=269+i;
 if(!db||V(db)<id||!V(db+4))return 0;
 u32 row=V(db+4)+(id-1)*0x4e4;
 return V(row)==id?row:0;
}
static void bank_reward(EXSave *s,u32 amount){
 if(!exp_credit(amount,0,0)&&s->credit<=0xffffffffu-amount)s->credit+=amount;
}
static void campaign_victory(EXSave *s){
 if(s->roaming_battle){
    if(s->roaming_battle>8)return;
    int i=s->roaming_battle-1;
    if((s->contracts&(1u<<i))||s->recruit_until[i]>now())return;
    bank_reward(s,companies[i].reward/((s->defeated&(1u<<i))?2:1));
    s->defeated|=1u<<i;s->prison|=1u<<i;
    s->recruit_until[i]=ROAM_PRISON;
    s->notice=i+1;
    return;
 }
 if(s->raid_kind>=3){
    const u32 gold[]={1500000,500000,1000000,5000000};
    int i=s->raid_kind-3;
    bank_reward(s,gold[i]);
    s->boss_wins|=1u<<i;
    s->boss_until[i]=now()+90;
    s->alloy+=i==3?10:i==1?3:1;
    s->engine+=i==3?10:i==2?3:1;
    if(i==3)s->core++;
    if(exp_random(s)%100<10){
        s->rare++;
        s->engine+=5;
        s->alloy+=5;
    }
    s->notice=9+i;
 }else s->raid_after=now()+90;
 s->raid_kind=s->raid_news=s->boss_deadline=0;
}
static void guard_monthly(EXSave *s);
static void district_tick(EXSave *s);
static void campaign_tick(EXSave *s){
 district_tick(s);
 guard_monthly(s);
 if(!s->wave&&!s->raid_fighting&&s->raid_kind>=3&&s->boss_deadline&&now()>=s->boss_deadline){
    s->raid_kind=s->raid_news=s->boss_deadline=0;
 }
 if(s->reserve_kind&&s->reserve_deadline&&now()>=s->reserve_deadline)s->reserve_kind=0;
 if(!s->raid_kind&&s->reserve_kind)swap_raid(s);
 if(s->subject&&now()>=s->finish&&!s->notice){
    s->study[s->subject-1]++;
    s->notice=12+s->subject;
    s->subject=s->finish=0;
 }
 if(s->credit&&exp_credit(s->credit,0,0))s->credit=0;
}
static const char *subjects[]={
 "보병 화력 +3%","보병 피해 -2%","기갑 화력 +4%","기갑 피해 -3%",
 "항공 화력 +4%","항공 피해 -3%","전군 화력 +1%","치명타 +1%p",
 "야전 치료 확률 +2%p","기계 수리 확률 +2%p","파견 경험치 +5%","전군 피해 -1%"
};
static void campaign_news(u32 parent,EXSave *s){
 char line[200];u32 n=s->notice;s->notice=0;
 if(!n||n>25)return;
 if(n==25){
    if(s->alert_city)FMT(line,"%s 수비 요청 / 7일 이내 지원군 출격 가능. 기한 경과 시 자동 방어합니다.",town_name(s->alert_city));
    else return;
 }else if(n<=8){
    int i=n-1;
    if(s->recruit_until[i]==ROAM_PRISON)FMT(line,"%s 격파! 지휘관을 포룸 감옥에 수감했습니다.\nF6 인사 / 포로에서 석방 후 포룸 주점에서 90일간 영입할 수 있습니다.",EX_RAIDS[11+i].name);
    else if(s->recruit_until[i]>now())FMT(line,"%s 격파! 포룸 주점 영입 기한이 %d일 남았습니다.",EX_RAIDS[11+i].name,s->recruit_until[i]-now());
    else return;
 }else if(n<=12){
    FMT(line,"레이드 승리! 통치/독립 부대 > 제국/연합전/국가 점령에서 수령. 합금 %d / 동력기관 %d / 황제의 핵 %d / 희귀 보급품 누적 %d",s->alloy,s->engine,s->core,s->rare);
 }else FMT(line,"군사 연구 완료 / %s / %d단계",subjects[n-13],s->study[n-13]);
 scene_say(parent,n==25?60:n<=8?(s->recruit_until[n-1]==ROAM_PRISON?99+n:107+n):n==9?34:n<=12?61+n-10:59,"전황 보고",line);
}
static void military_school(u32 parent,EXSave *s){
 if(!town(1)||!facility(town(1),17)){message(parent,"포룸 연구소가 필요합니다.");return;}
 char line[220],labels[3][68];const char *choices[5];
 const u32 price[]={100000,200000,400000,700000,1000000,1500000,2000000,3000000,5000000,10000000};
 const u32 days[]={5,7,10,15,20,25,30,40,60,60},need[]={0,0,0,0,0,1,2,3,5,10};
 if(s->subject){
    FMT(line,"%s / 완료까지 %d일",subjects[s->subject-1],s->finish>now()?s->finish-now():0);
    message(parent,line);return;
 }
 for(int base=0;;base=(base+3)%12){
    for(int j=0;j<3;j++){
        FMT(labels[j],"%s (%d/10)",subjects[base+j],s->study[base+j]);
        choices[j]=labels[j];
    }
    choices[3]="다음 연구";choices[4]="닫기";
    int pick=scene_select(parent,89,choices,5);
    if(pick==3)continue;
    if(pick<0||pick>=3)return;
    int k=base+pick;u32 level=s->study[k];
    if(level>=3&&!facility(town(1),3)){message(parent,"4단계부터 정부청사가 필요합니다.");return;}
    if(level>=10){message(parent,"최대 단계입니다.");return;}
    u32 *stock=k%2?&s->alloy:&s->engine;
    FMT(line,"%s / %d일 / %d 엘더 / %s %d개 필요 (보유 %d)",subjects[k],days[level],price[level],
        k%2?"합금":"동력기관",need[level],*stock);
    scene_say(parent,89,"군사 연구",line);
    const char *confirm[]={"연구 시작","취소","급행 / 2배 비용"};
    int rush=project_director(town(1),0x17)!=0;
    int mode=scene_select(parent,89,confirm,rush?3:2);
    if(mode!=0&&!(rush&&mode==2))return;
    u32 fee=price[level]*(mode==2?2:1);
    u32 duration=mode==2?(days[level]+1)/2:days[level];
    if(*stock<need[level]||V(resource(0))<fee){message(parent,"자금 또는 재료 부족");return;}
    V(resource(0))-=fee;*stock-=need[level];
    s->subject=k+1;s->finish=now()+duration;return;
 }
}
/* Share the same world pixel position between the map and field encounter. */
/* Use the same route for drawing, targeting, and interception. 
   Alternate campaign maps retain their own town positions. */
static void road_position(int row,u32 start,u32 end,int time,int *x,int *y){
 if(row<0||row>=374||time<=0||time>=144)return;
 const unsigned short *r=road_paths[row];
 int a=V(start+0x34)+240*V(start+0x38),b=V(end+0x34)+240*V(end+0x38);
 if(a==r[1]&&b==r[0])time=144-time;
 else if(a!=r[0]||b!=r[1])return;
 const int step[]={1,-1,240,-240,2651,-2651};
 int n=(r[3]*time+72)/144,p=r[2];
 for(int i=r[4];i<r[5]&&n;i++){
   int code=road_steps[i],count=(code>>3)+1;
   if(n<count)count=n;
   p+=step[code&7]*count;n-=count;
 }
 *x=(p%240)*32;*y=(p/240)*32;
}
static int patrol_xy(int i,int *x,int *y){
 u32 pos=town_actor(company_site(i));if(!pos)return 0;
 *x=32*(int)V(pos+0x34);*y=32*(int)V(pos+0x38);
 int elapsed=(int)(V(0x48d388)%720)-576;
 if(elapsed>0){
    u32 end=town_actor(company_site(i)==companies[i].inn?companies[i].route:companies[i].inn);
    if(end){
      *x+=(32*(int)V(end+0x34)-*x)*elapsed/144;
      *y+=(32*(int)V(end+0x38)-*y)*elapsed/144;
   road_position(i,pos,end,elapsed,x,y);
    }
 }
 return 1;
}
static int march_fallback(EXSave *s,int *x,int *y){
 if(!s->invader||s->invader>6||!s->alert_city||s->fallen||now()>=s->alert_end)return 0;
 u32 start=town_actor(raid_homes[s->invader-1]),end=town_actor(s->alert_city);
 if(!start||!end)return 0;
 int hours=(int)(s->alert_end*24-V(0x48d388))-24;
 if(hours<0)hours=0;if(hours>144)hours=144;
 *x=32*((int)V(start+0x34)*hours+(int)V(end+0x34)*(144-hours))/144;
 *y=32*((int)V(start+0x38)*hours+(int)V(end+0x38)*(144-hours))/144;
 if(s->alert_city>=2&&s->alert_city<=62)road_position(8+61*(s->invader-1)+s->alert_city-2,start,end,144-hours,x,y);
 return 1;
}
/* NATIVE_MARCH */
static u32 field_interceptor(int x,int y){
 u32 w=world(),best=0;int limit=65*65;
 if(!w)return 0;
 for(int k=0;k<100;k++){
    u32 actor=V(w+0xac+4*k);if(!actor)continue;
    u32 a=V(actor+0x808);
    if(!army_ok(a)||V(a+8)||!V(a+4)||V(a+0x10)!=actor||V(a+0x18)>=3)continue;
    int dx=32*(int)V(actor+0x34)-x,dy=32*(int)V(actor+0x38)-y;
    if(dx < -64||dx>64||dy < -64||dy>64)continue;
    int d=dx*dx+dy*dy;if(d<=4096&&d<limit){best=a;limit=d;}
 }
 return best;
}
static u32 patrol_contact(int i){
 int x,y;return patrol_xy(i,&x,&y)?field_interceptor(x,y):0;
}
static u32 patrol_garrison(int i){
 int x,y;if(!patrol_xy(i,&x,&y))return 0;
 const int site=company_site(i);
 for(int k=0;k<2;k++){
    u32 id=k?(site==companies[i].inn?companies[i].route:companies[i].inn):site;
    u32 t=town_actor(id);if(!t)continue;
    int dx=32*(int)V(t+0x34)-x,dy=32*(int)V(t+0x38)-y;
    if(dx>=-64&&dx<=64&&dy>=-64&&dy<=64&&dx*dx+dy*dy<=4096)return town(id);
 }
 return 0;
}
static int patrol_start(u32 parent,EXRuntime *rt,int i,u32 a){
 if(!rt||i<0||i>=8||!army_ok(a)||V(a+0x18)>=3||G(81)||(G(82)&3)||G(19)||V(0x4880e0)||expedition_battle_active())return 0;
 EXSave *s=&rt->save;
 if((s->contracts&(1u<<i))||s->recruit_until[i]>now()||s->roaming_battle)return 0;
 if(V(a+8)?V(a+8)!=patrol_garrison(i):a!=patrol_contact(i))return 0;
 rt->raid_battle=s->raid_fighting=1;s->roaming_battle=i+1;
 if(!((F2)A_BATTLE)(a,(32+i)*256+20+i*10)){
    rt->raid_battle=s->raid_fighting=s->roaming_battle=0;message(parent,"출격 실패");return 0;
 }
 return 1;
}
static void company_meet(u32 parent,EXRuntime *rt,int i){
 EXSave *s=&rt->save;u32 row=guest_row(i);char line[220];
 if(!row||(s->contracts&(1u<<i))||s->recruit_until[i]>now())return;
 u32 site=company_site(i),level=20+i*10;
 int x,y;if(!patrol_xy(i,&x,&y))return;
 FMT(line,"%s Lv%d / %s 부근 (%d, %d) / %d 엘더\n전투군단으로 두 칸 이내 접근. 승리하면 지휘관을 포룸 감옥에 수감합니다.",
    (const char *)(row+0x18),level,town_name(site),x/32,y/32,companies[i].reward/((s->defeated>>i&1)?2:1));
 scene_say(parent,92+i,EX_RAIDS[11+i].name,line);
 u32 contact=patrol_contact(i),base=patrol_garrison(i);
 if(contact){
    char label[64];FMT(label,"제%d군단 야전 교전",V(contact+0x14));
    const char *opts[]={label,"닫기","주둔 군단 출격"};
    int mode=scene_select(parent,92+i,opts,base?3:2);
    if(mode==0){patrol_start(parent,rt,i,contact);return;}
    if(mode!=2||!base)return;
 }else{
    const char *confirm[]={base?"주둔 군단 출격":"요격 방법","닫기"};
    if(scene_select(parent,92+i,confirm,2)!=0)return;
 }
 if(!base){
    message(parent,"이동 중인 부대입니다. 전투군단을 두 칸 안으로 이동한 뒤 다시 선택하세요.");return;
 }
 u32 a=choose_army(parent,base,-2);
 if(a)patrol_start(parent,rt,i,a);
}
static int roaming_count(const EXSave *s){
 int n=0;
 for(int i=0;i<8;i++)if(s->recruit_until[i]==ROAM_PRISON)n++;
 return n;
}
static void release_company(EXSave *s,int i){
 s->prison&=~(1u<<i);
 s->recruit_until[i]=now()+90;
 if(s->notice==i+1u)s->notice=0;
}
static void release_captain(u32 parent,EXSave *s,int i){
 u32 row=guest_row(i);char text[192];
 FMT(text,"%s / Lv%d / 계약금 %d 엘더\n석방하면 포룸 주점에서 90일간 기다립니다. 기한이 지나면 다시 출전합니다.",
     row?(const char *)(row+0x18):"떠돌이 지휘관",20+i*10,companies[i].fee);
 scene_say(parent,100+i,EX_RAIDS[11+i].name,text);
 const char *confirm[]={"보류","석방 확정"};
 if(scene_select(parent,100+i,confirm,2)!=1||s->recruit_until[i]!=ROAM_PRISON||(s->contracts&(1u<<i)))return;
 release_company(s,i);
 scene_say(parent,108+i,"석방 완료","90일 안에 포룸 주점 주인에게 말을 걸어 영입하세요.");
}
static int company_hireable(EXSave *s,int i,u32 city){
 return (city==1||city==companies[i].inn)&&s->recruit_until[i]!=ROAM_PRISON&&
    s->recruit_until[i]>now()&&!(s->contracts&(1u<<i));
}
static void company_menu(u32 parent,EXRuntime *rt){
 EXSave *s=&rt->save;
 for(int base=0;;base=(base+3)%9){
    char label[3][100],line[200];const char *opts[5];
    int count=base==6?2:3;
    for(int j=0;j<count;j++){
        int i=base+j;
        const char *status=(s->contracts>>i)&1?"계약 완료":s->recruit_until[i]>now()?"주점":"활동";
        if(s->recruit_until[i]==ROAM_PRISON)FMT(label[j],"%s / 포룸 감옥",EX_RAIDS[11+i].name);
        else if(!(s->contracts&(1u<<i))&&s->recruit_until[i]>now())FMT(label[j],"%s 주점 %d일",EX_RAIDS[11+i].name,s->recruit_until[i]-now());
        else FMT(label[j],"%s / %s",EX_RAIDS[11+i].name,status);
        opts[j]=label[j];
    }
    opts[count]="다음 명단";opts[count+1]="닫기";
    int pick=scene_select(parent,88,opts,count+2);
    if(pick==count)continue;
    if(pick<0||pick>=count)return;
    int i=base+pick;const Company *c=&companies[i];u32 row=guest_row(i);
    if(!row){message(parent,"지휘관 자료를 확인하세요.");return;}
    if((s->contracts>>i)&1)return;
    if(s->recruit_until[i]==ROAM_PRISON){release_captain(parent,s,i);return;}
    if(s->recruit_until[i]>now()){
        FMT(line,"%s / 포룸·%s 주점 / %d일 남음 / 계약금 %d 엘더",(const char *)(row+0x18),town_name(c->inn),s->recruit_until[i]-now(),c->fee);
        scene_say(parent,108+i,"영입 제안",line);
        u32 t=ui_town(parent);
        if(!t||!company_hireable(s,i,V(t+4)))return;
        const char *confirm[]={"계약 후 포룸으로","보류"};
        if(scene_select(parent,88,confirm,2)==0){
            if(!sign_contract(town(1),row,c->fee)){message(parent,"자금과 영입 명단을 확인하세요.");return;}
            s->contracts|=1u<<i;s->prison&=~(1u<<i);s->recruit_until[i]=0;message(parent,"포룸 막사에 합류했습니다.");
        }
        return;
    }
    company_meet(parent,rt,i);
    return;
 }
}
static void frontier_office(u32 parent,EXSave *s);
static void raid_menu(u32 parent,EXRuntime *rt){
 const char *tabs[]={"레이드 출격","떠돌이 용병단/주점","포룸 지휘관 영입","영지/강화/연구","닫기"};
 int choice=scene_select(parent,ART_GARRISON,tabs,5);
 if(choice==0)raid_sortie(parent,rt);
 if(choice==1)company_menu(parent,rt);
 if(choice==2){
    if(ui_town(parent)==town(1))officer_menu(parent,town(1));
    else message(parent,"포룸에서 계약할 수 있습니다.");
 }
 if(choice==3)frontier_office(parent,&rt->save);
}

/* Paid local militia bypass the nine mobile army slots. */
EXPORT u32 SC we_guard_post(u32 t){
 if(!t||G(94)!=0x43504e31u)return 0;
 int i=raid_faction(V(t+4));
 if(i<0||!(G(96)&(1u<<i)))return 0;
 EXRuntime *rt=exp_get(0);
 return rt&&(rt->save.guard[i]>0||(rt->save.crown&&(rt->save.peace&(1u<<i))));
}
static u32 available_governor(u32 ident){
 u32 home=town(1),head=home?V(home+0x50a4c):0;
 if(!head||!ident)return 0;
 for(u32 node=V(head),n=0;node&&node!=head&&n<V(home+0x50a50);node=V(node),n++){
    u32 p=V(node+8);
    if(p&&V(p)==ident&&V(p+8)==3&&exp_free(home,p))return p;
 }
 return 0;
}
static void guard_monthly(EXSave *s){
 u32 month=now()/30+1;
 if(s->guard_month==month)return;
 s->guard_month=month;
 for(int i=0;i<6;i++){
    if(!s->guard[i])continue;
    if(s->crown&&(s->peace&(1u<<i))&&G(94)==0x43504e31u&&(G(96)&(1u<<i)))continue;
    u32 p=available_governor(s->governor[i]);
    if(!p)s->governor[i]=0;
    u32 fee=30000*s->guard[i];
    if(!(G(96)&(1u<<i))||V(resource(0))<fee){
        s->guard[i]=s->governor[i]=0;continue;
    }
    V(resource(0))-=fee;
    if(exp_random(s)%100<20){
        u32 strength=40+15*s->guard[i]+(p?V(p+0x48)/4:0);
        if(exp_random(s)%100>=strength){
            if(!--s->guard[i])s->governor[i]=0;
        }
    }
 }
}
static void territory(u32 parent,EXSave *s){
 for(int base=0;;base=3-base){
    char text[3][90],line[180];const char *rows[5];
    for(int j=0;j<3;j++){
        int i=base+j;
        if(s->crown&&(s->peace&(1u<<i)))
            FMT(text[j],"%s / %s",town_name(raid_homes[i]),G(96)&(1u<<i)?"협약 수비":"종전");
        else FMT(text[j],"%s / %s / 수비 %d",town_name(raid_homes[i]),G(96)&(1u<<i)?"점령":"미점령",s->guard[i]);
        rows[j]=text[j];
    }
    rows[3]="다음 지역";rows[4]="닫기";
    int choice=scene_select(parent,ART_GARRISON,rows,5);
    if(choice==3)continue;
    if(choice<0||choice>=3)return;
    int i=base+choice;
    u32 t=town(raid_homes[i]);
    if(!t||G(94)!=0x43504e31u||!(G(96)&(1u<<i)))return;
    int present=0;
    for(int k=0;k<15;k++){
        u32 a=V(t+0x50654+4*k);
        if(army_ok(a)&&V(a+8)==t&&V(a+0x18)<3)present=1;
    }
    if(s->crown&&(s->peace&(1u<<i))){
        scene_say(parent,81,town_name(raid_homes[i]),"종전 협약으로 현지 수비대가 본거지를 지킵니다. 주력 군단이 철수해도 점령을 유지하고 월 수비 비용을 내지 않습니다.");
        if(s->guard[i]){
            const char *release[]={"추가 수비대와 총독 해임","유지"};
            if(scene_select(parent,82,release,2)==0)s->guard[i]=s->governor[i]=0;
        }
        return;
    }
    if(!present&&!s->guard[i]){message(parent,"점령 군단이 철수하기 전에 창설하세요.");return;}
    u32 p=available_governor(s->governor[i]);
    FMT(line,"현지 수비대 %d/3 / 월 유지비 %d / 총독 %s. 총독이 포룸 대기 중일 때 방어 보너스가 적용됩니다.",
        s->guard[i],30000*s->guard[i],p?(const char *)(p+0x18):"없음");
    scene_say(parent,60,town_name(raid_homes[i]),line);
    const char *actions[]={"수비 증원 30만","총독 자동 추천","수비대 해산","닫기"};
    int action=scene_select(parent,ART_GARRISON,actions,4);
    if(action==0){
        if(s->guard[i]>=3||V(resource(0))<300000){message(parent,"최대 단계이거나 자금이 부족합니다.");return;}
        V(resource(0))-=300000;s->guard[i]++;
    }else if(action==1&&s->guard[i]){
        u32 best=0;
        u32 home=town(1),h=home?V(home+0x50a4c):0;
        if(!h)return;
        for(u32 node=V(h),j=0;node&&node!=h&&j<V(home+0x50a50);node=V(node),j++){
            u32 candidate=V(node+8);
            if(!exp_free(home,candidate)||V(candidate+8)!=3||!V(candidate)||V(candidate)>276||
               exp_contains(s->governor,6,V(candidate)))continue;
            if(!best||V(candidate+0x48)>V(best+0x48))best=candidate;
        }
        if(!best){message(parent,"대기 중인 후보가 없습니다.");return;}
        FMT(line,"%s Lv%d / 총독 임명",(const char *)(best+0x18),V(best+0x48));
        const char *confirm[]={line,"취소"};
        if(scene_select(parent,ART_GARRISON,confirm,2)==0)s->governor[i]=V(best);
    }else if(action==2){
        const char *confirm[]={"해산 후 철수","취소"};
        if(scene_select(parent,ART_GARRISON,confirm,2)==0)s->guard[i]=s->governor[i]=0;
    }
 }
}
static int machine_grade(u32 m){
 for(int k=0;k<28;k++)if(!*(unsigned char *)(m+12+k)){
    u32 tag=V(m+40);
    if(!tag)return 0;
    if((tag&0xffffff00u)==0x52574b00u&&(tag&255)<=15)return tag&255;
    return -1;
 }
 return -1;
}
static int legendary_name(u32 m){
 const char *names[]={"철왕","뇌격전차","천둥매","밤까마귀"};
 const char *name=(const char *)(m+12);
 for(int i=0;i<4;i++){
    int j=0;
    while(name[j]&&name[j]==names[i][j])j++;
    if(!name[j]&&!names[i][j])return 1;
 }
 return 0;
}
static void workshop(u32 parent,EXSave *s){
 u32 home=town(1),h=home?V(home+0x50a64):0;
 if(!h)return;
 for(int page=0;;){
    u32 machines[3],count=0,seen=0;
    const char *rows[5];char labels[3][82],line[180];
    for(u32 node=V(h),i=0;node&&node!=h&&i<V(home+0x50a68);node=V(node),i++){
        u32 m=V(node+8);
        if(!m||V(m+0x8c)||machine_grade(m)<0)continue;
        if(seen++<page)continue;
        if(count==3)break;
        machines[count]=m;
        FMT(labels[count],"%s +%d",(const char *)(m+12),machine_grade(m));
        rows[count]=labels[count];count++;
    }
    if(!count){message(parent,"포룸 정비창의 미배치 기체가 필요합니다.");return;}
    rows[count]="다음 기체";rows[count+1]="닫기";
    int choice=scene_select(parent,ART_GARRISON,rows,count+2);
    if(choice==(int)count){page=seen>page+3?page+3:0;continue;}
    if(choice<0||choice>=(int)count)return;
    u32 m=machines[choice],id=V(m+4),grade=machine_grade(m);
    u32 limit=id>=17&&id<=21?5:legendary_name(m)?10:(s->ancient&1)?15:10;
    if(grade>=limit){message(parent,"현재 강화 한도입니다.");return;}
    u32 cost=50000*(grade+1)*(grade+1),need=grade/3;
    FMT(line,"%s / %d 엘더 / 합금 %d / HP +5%%, 화력과 방어 +3%%",labels[choice],cost,need);
    scene_say(parent,87,"기체 강화",line);
    const char *confirm[]={"강화 진행","취소"};
    if(scene_select(parent,ART_GARRISON,confirm,2)!=0)return;
    if(V(resource(0))<cost||s->alloy<need){message(parent,"자금 또는 합금 부족");return;}
    if(!V(m+0x58)||V(m+0x54)>V(m+0x58))return;
    for(int off=0x58;off<=0x6c;off+=4)if(V(m+off)>1000000)return;
    for(int off=0x58;off<=0x6c;off+=4){
        u32 pct=off==0x58?5:3;
        u32 gain=(V(m+off)*pct+50)/(100+grade*pct);
        V(m+off)+=gain;
        if(off==0x58)V(m+0x54)+=gain;
    }
    V(m+40)=0x52574b00u|(grade+1);
    V(resource(0))-=cost;s->alloy-=need;
    message(parent,"기체 강화 완료");return;
 }
}
static void district_office(u32 parent,EXSave *s);
static void dominion_menu(u32,EXSave *);
static void field_guard(u32,EXRuntime *,u32);
static void frontier_office(u32 parent,EXSave *s){
 const char *opts[]={"통치/독립 부대","군사 연구","정비창 기체 강화","고대 제국 연구","닫기"};
 int pick=scene_select(parent,ART_GARRISON,opts,5);
 if(pick==0)district_office(parent,s);
 if(pick==1)military_school(parent,s);
 if(pick==2){
    if(ui_town(parent)==town(1))workshop(parent,s);
    else message(parent,"포룸 정비창에서 강화하세요.");
 }
 if(pick==3){
    if(!(s->boss_wins&8)){message(parent,"황제의 유산을 격파해야 합니다.");return;}
    const char *tech[]={"초월 개조 +15","통합 유지비 -10%","전군 야전 정비","제국 지휘 화력 +10%","파견 경험치 +50%","재생 장갑"};
    const u32 costs[]={25000000,15000000,30000000,10000000,30000000,50000000};
    for(int base=0;;base=3-base){
        const char *rows[]={tech[base],tech[base+1],tech[base+2],"다음 연구","닫기"};
        int choice=scene_select(parent,89,rows,5);
        if(choice==3)continue;
        if(choice<0||choice>=3)return;
        int k=base+choice;
        if(s->ancient&(1u<<k)){message(parent,"이미 연구했습니다.");return;}
        char line[160];
        FMT(line,"%s / %d 엘더 / 황제의 핵 %d개 필요 (보유 %d)",tech[k],costs[k],k==0,s->core);
        scene_say(parent,89,"고대 제국 연구",line);
        const char *confirm[]={"즉시 연구","취소"};
        if(scene_select(parent,89,confirm,2)!=0)return;
        if(V(resource(0))<costs[k]||(!k&&!s->core)){message(parent,"자금이나 핵이 부족합니다.");return;}
        if(!k)s->core--;
        s->ancient|=1u<<k;V(resource(0))-=costs[k];
        message(parent,"연구 완료");return;
    }
 }
}

/* Regional contracts hire local staff and do not occupy army records. */
static int open_district(u32 city){
 u32 t=town(city);
 return city>=2&&city<=62&&t&&country(t)>=2&&country(t)<=11&&!(V(t+0x10)&3);
}
static u32 route_next(u32 from){
 for(int step=1;step<=61;step++){
    u32 city=2+(from+step-2)%61;
    if(open_district(city))return city;
 }
 return 0;
}
static const char *route_names[]={"상단 1","상단 2","상단 3","수송대 1","수송대 2","수송대 3","공연단 1","공연단 2"};
static void district_tick(EXSave *s){
 for(int i=0;i<8;i++){
    if(!s->route[i]||now()<s->arrival[i])continue;
    if(open_district(s->route[i])){
        u32 reward=i<3?26000:i<6?18000:22000;
        if(s->income[i]<=2000000000u-reward)s->income[i]+=reward;
    }
    if(i>=6&&open_district(s->route[i]))s->show[i-6]=s->route[i];
    u32 next=s->origin[i]>>8;if(next==s->route[i]||!next||!open_district(next))next=route_pick(s,i); /* high byte stores one validated waypoint */
    s->origin[i]=s->route[i];
    s->route[i]=next>=2&&open_district(next)&&next!=s->origin[i]?next:route_next(s->origin[i]);
    s->arrival[i]=now()+(i<3?12:i<6?9:10);
 }
 if(s->alert_city&&!s->defense_battle&&now()>=s->alert_end){
    u32 city=s->alert_city;
    if(s->invader)loss_city(s);else if(exp_random(s)%100>=35+15*s->militia[city]&&s->militia[city])s->militia[city]--;
    s->alert_city=0;
 }
 if(s->guard_month==now()/30+1)return;
 if(s->crown)bank_reward(s,s->crown==2?500000:100000);
 for(int city=2;city<=62;city++){
    u32 rank=s->militia[city];
    if(!rank||s->fallen==city||!open_district(city))continue;
    bank_reward(s,15000*rank);
    if(!s->notice&&!s->fallen&&!s->alert_city&&exp_random(s)%100<15){
        s->alert_city=city;s->alert_end=now()+7;s->notice=25;
    }
 }
}
static int next_stop(u32 parent,int i,u32 current){
 u32 ids[61];int count=0;
 for(u32 c=2;c<=62;c++)if(c!=current&&open_district(c))ids[count++]=c;
 if(!count){message(parent,"다른 안전한 도시가 없습니다.");return 0;}
 int start=0,n=count;
 while(n>4){
    const char *opts[5];char labels[4][88];
    int step=(n+3)/4,k=0;
    for(int a=start;a<start+n;a+=step){
        int b=a+step-1;if(b>=start+n)b=start+n-1;
        FMT(labels[k],"%s ~ %s",town_name(ids[a]),town_name(ids[b]));
        opts[k]=labels[k];k++;
    }
    opts[k]="취소";int j=scene_select(parent,116+i/3,opts,k+1);
    if(j<0||j>=k)return 0;
    start+=j*step;n-=j*step;if(n>step)n=step;
 }
 const char *opts[5];for(int j=0;j<n;j++)opts[j]=town_name(ids[start+j]);opts[n]="취소";
 int k=scene_select(parent,116+i/3,opts,n+1);if(k<0||k>=n)return 0;
 return ids[start+k];
}
static void manage_party(u32 parent,EXSave *s,int i){
 char line[220];u32 goal=s->route[i],next=s->origin[i]>>8;
 if(goal)FMT(line,"%s 도착까지 %d일 / 다음 %s / 미정산 %d 엘더",town_name(goal),s->arrival[i]>now()?s->arrival[i]-now():0,next?town_name(next):"자동 순회",s->income[i]);
 else FMT(line,"창설 20만 / %d일마다 %d 엘더 / 미정산 %d 엘더",i<3?12:i<6?9:10,i<3?26000:i<6?18000:22000,s->income[i]);
 scene_say(parent,116+i/3,route_names[i],line);
 const char *actions[]={goal?"계약 종료":"20만 지불 / 창설","수익 정산","닫기","다음 목적지 예약","예약 / 반복 노선"};
 int action=scene_select(parent,116+i/3,actions,goal?5:3);
 if(action==1){
    if(!s->income[i]){message(parent,"정산할 수익이 없습니다.");return;}
    u32 money=s->income[i];
    if(exp_credit(money,0,0)){
        s->income[i]=0;FMT(line,"%d 엘더를 정산했습니다.",money);scene_say(parent,116+i/3,route_names[i],line);
    }else message(parent,"보유 자금 한도를 확인하세요.");
 }else if(action==3&&goal){
    int city=next_stop(parent,i,goal);if(!city)return;
    FMT(line,"%s 도착 후 %s로 이동합니다. 도착 전에 목적지가 위험해지면 자동 순회로 복귀합니다.",town_name(goal),town_name(city));
    scene_say(parent,116+i/3,route_names[i],line);
    const char *ask[]={"한 구간 예약","취소"};
    if(scene_select(parent,116+i/3,ask,2)==0&&s->route[i]==goal&&open_district(city))s->origin[i]=(s->origin[i]&255)|(city<<8);
 }else if(action==4&&goal)route_plan(parent,s,i);
 else if(action==0){
    if(goal){
        const char *confirm[]={"계약 종료 확정","계속 운영"};
        if(scene_select(parent,116+i/3,confirm,2)==0){s->origin[i]=s->arrival[i]=s->route[i]=0;memset(s->trips[i],0,16);}
    }else{
        if(i<3&&!(s->completed&TRADE_LICENSE)){message(parent,"상단 협약 연구가 필요합니다.");return;}
        u32 dest=route_next(2+i*7);
        if(!dest||V(resource(0))<200000){message(parent,"자금 또는 안전한 도시 부족");return;}
        V(resource(0))-=200000;s->origin[i]=1;s->route[i]=dest;s->arrival[i]=now()+(i<3?12:i<6?9:10);
    }
 }
}
static void routes_menu(u32 parent,EXSave *s){
 for(int base=0;;base=(base+3)%9){
    const char *rows[5];char labels[3][96];int count=base==6?2:3;
    for(int j=0;j<count;j++){
        int i=base+j;
        if(s->route[i])FMT(labels[j],"%s %s %d일",route_names[i],town_name(s->route[i]),s->arrival[i]>now()?s->arrival[i]-now():0);
        else FMT(labels[j],"%s / %s",route_names[i],s->income[i]?"정산 가능":"미운영");
        rows[j]=labels[j];
    }
    rows[count]="다음 부대";rows[count+1]="닫기";
    int pick=scene_select(parent,84+base/3,rows,count+2);
    if(pick==count)continue;
    if(pick<0||pick>=count)return;
    manage_party(parent,s,base+pick);return;
 }
}
static void district_office(u32 parent,EXSave *s){
 const char *rows[]={"용병단 본거지","현지 수비대","독립 상단/수송/공연",s->fallen&&s->alert_city?"탈환전 출격":"긴급 방어전","제국/연합전/국가 점령"};
 int choice=scene_select(parent,60,rows,5);
 if(choice==4)dominion_menu(parent,s);
 if(choice==0)territory(parent,s);
 if(choice==2)routes_menu(parent,s);
 if(choice==1){
    u32 t=ui_town(parent),city=t?V(t+4):0;
    if(!open_district(city)){message(parent,"안전한 일반 도시에서 이용하세요.");return;}
    int present=0;
    for(int j=0;j<15;j++){
        u32 a=V(t+0x50654+4*j);
        if(army_ok(a)&&V(a+8)==t&&V(a+0x18)<3)present=1;
    }
    if(!present){message(parent,"창설과 증원에는 전투군단이 필요합니다.");return;}
    char line[160];
    FMT(line,"수비 %d/3 / 단계당 월 순수익 15000 / 위기 시 7일간 지원 가능",s->militia[city]);
    scene_say(parent,60,town_name(city),line);
    const char *opts[]={"20만 지불 / 증원","닫기","수비대 편성"};
    int act=scene_select(parent,60,opts,3);
    if(act==2&&s->militia[city])guard_plan(parent,s,city);
    if(act!=0)return;
    if(s->militia[city]>=3||V(resource(0))<200000){message(parent,"최대 단계 또는 자금 부족");return;}
    V(resource(0))-=200000;s->militia[city]++;
 }
 if(choice==3){
    EXRuntime *rt=exp_get(0);
    u32 city=s->alert_city,t=city?town(city):0;
    if(!rt||!t||now()>=s->alert_end||(!open_district(city)&&!(city==s->fallen&&s->former&&s->invader))){message(parent,"현재 지원 가능한 도시가 없습니다.");return;}
    char line[120];
    FMT(line,"%s / %d일 남음 / 승리하면 합금 2개. 수비대 패배 시 수비 단계 -1",town_name(city),s->alert_end-now());
    scene_say(parent,82,"긴급 방어전",line);
    const char *def[]={"현지 수비대 직접 지휘","정규 군단 출격","취소"};
    int mode=scene_select(parent,82,def,3);
    if(!mode){field_guard(parent,rt,t);return;}
    if(mode!=1)return;
    u32 a=choose_army(parent,t,-1);
    if(!army_ok(a)||V(a+8)!=t||V(a+0x18)>=3||G(81)||(G(82)&3)||G(19)||V(0x4880e0)||expedition_battle_active())return;
    u32 rank=s->militia[city];
    rt->raid_battle=s->raid_fighting=s->defense_battle=1;
    if(!defense_start(s,a,rank)){
        rt->raid_battle=s->raid_fighting=s->defense_battle=0;
        message(parent,"출격 실패");
    }
 }
}

static int trainee(u32 t,u32 p){
 if(!exp_free(t,p)||samurai(p)||V(p+0x38)>7||(V(p+8)!=1&&V(p+8)!=3))return 0;
 for(int i=0;i<4;i++)if(V(p+0xb4+0x10c*i))return 0;
 return 1;
}
static void dojo(u32 parent,u32 home){
 for(int start=0;;){
    u32 people[3];int count=0;
    for(int group=0;group<2;group++){
        u32 head=V(home+(group?0x50a58:0x50a4c));
        for(u32 n=head?V(head):0,i=0;n&&n!=head&&i<10000;n=V(n),i++){
            u32 p=V(n+8);
            if(!trainee(home,p))continue;
            if(count>=start&&count<start+3)people[count-start]=p;
            count++;
        }
    }
    if(!count){scene_say(parent,64,"동방 도장","포룸에서 대기 중인 보병 계열 대원이 필요합니다. 무기와 보조 장비를 모두 해제하세요.");return;}
    char line[3][88];const char *opts[5];int n=count-start;if(n>3)n=3;
    for(int j=0;j<n;j++){
        u32 p=people[j];FMT(line[j],"%s Lv%d / %s",(const char *)(p+0x18),V(p+0x48),legacy_jobs[V(p+0x38)]);opts[j]=line[j];
    }
    int end=n;if(count>3)opts[end++]="다음 명단";opts[end]="닫기";
    int pick=scene_select(parent,64,opts,end+1);
    if(pick<0||pick>=end)return;
    if(pick==n){start=start+n<count?start+n:0;continue;}
    u32 p=people[pick];char detail[160];
    FMT(detail,"%s / 20만 엘더. 현재 레벨과 능력치를 유지합니다. 일본도는 도시 상점에서 구매하세요. 전승 전까지 전직을 되돌릴 수 없습니다.",(const char *)(p+0x18));
    scene_say(parent,91,"사무라이 전직",detail);
    const char *yes[]={"20만 / 전직","취소"};
    if(scene_select(parent,91,yes,2)!=0)return;
    if(!trainee(home,p)||V(resource(0))<200000){message(parent,"훈련 조건이나 비용을 확인하세요.");return;}
    set_samurai(p);V(resource(0))-=200000;
    scene_say(parent,91,"수련 완료","전직을 마쳤습니다. 일본도를 장착하면 도약 베기를 사용합니다. 공중 공격은 불가능합니다.");return;
 }
}
static void east_menu(u32 parent,EXRuntime *rt){
 EXSave *s=&rt->save;
 u32 home=town(1);
 if(!home)return;
 char text[200];
 if(!s->east_stage){
    u32 best=0,h=V(home+0x50a4c);
    for(u32 n=h?V(h):0,j=0;n&&n!=h&&j<V(home+0x50a50);j++,n=V(n)){
        u32 p=V(n+8);
        if(alive(p)&&V(p+8)==3&&V(p+0x48)>best)best=V(p+0x48);
    }
    FMT(text,"동방 파견 성공 %d/3 / 경과 %d일 (90일 필요) / 최고 Lv%d (50 필요)",s->east_wins,now(),best);
    scene_say(parent,65,"동방에서 온 소문",text);
    if(now()<90||s->east_wins<3||best<50)return;
    const char *ask[]={"현지 수색 / 15만 / 15일","보류"};
    if(scene_select(parent,65,ask,2)!=0)return;
    if(V(resource(0))<150000){message(parent,"조사 비용이 부족합니다.");return;}
    V(resource(0))-=150000;s->east_due=now()+15;s->east_stage=1;
    return;
 }
 if(s->east_stage<=2){
    if(now()<s->east_due){
        FMT(text,"재방문까지 %d일",s->east_due-now());
        scene_say(parent,65,"검귀를 찾아서",text);return;
    }
    s->east_stage=2;
    scene_say(parent,66,"무사의 시험","포룸의 전투군단으로 동방 정예대 31명과 겨루세요. 패배하면 15일 뒤 재도전합니다.");
    const char *opts[]={"시험 참가","나중에"};
    if(scene_select(parent,91,opts,2)!=0)return;
    u32 a=choose_army(parent,home,-1);
    if(!army_ok(a)||V(a+8)!=home||V(a+0x18)>=3){message(parent,"포룸에 전투군단이 필요합니다.");return;}
    if(G(81)||(G(82)&3)||G(19)||V(0x4880e0)||expedition_battle_active())return;
    s->east_stage=3;rt->raid_battle=s->raid_fighting=1;
    if(!((F2)A_BATTLE)(a,40*256+60)){
        s->east_stage=2;rt->raid_battle=s->raid_fighting=0;message(parent,"출격 실패");
    }
    return;
 }
 if(s->east_stage==4){
    if(!sign_contract(home,guest_row(8),0)){message(parent,"포룸 영입 명단과 자료를 확인하세요.");return;}
    s->east_stage=5;bank_reward(s,300000);
    scene_say(parent,67,"마지막 무사의 맹세","카게마루가 일본도를 들고 포룸에 합류했습니다. 포상금 30만 엘더.");
    return;
 }
 if(s->east_stage!=5)return;
 scene_say(parent,64,"카게마루","동방에서 익힌 기술을 보여 드리겠습니다.");
 const char *names[]={"검술 / 화력 +10%","경갑 / 회피 +30","잔심 / 치명타 +10%","심안 / 명중 +30","절단술 / 대갑 120","검성 / 대인 +50%"};
 const u32 costs[]={500000,1000000,2000000,3000000,5000000,10000000};
 for(int page=0;;page=3-page){
    char tech[3][72];const char *rows[5];
    for(int j=0;j<3;j++){
        int k=page+j;FMT(tech[j],"%s%s",s->east_tech&(1u<<k)?"완료 ":"",names[k]);rows[j]=tech[j];
    }
    rows[3]=page?"앞 기술":"다음 기술";
    rows[4]=page?"닫기":"사무라이 전직";
    int choice=scene_select(parent,79,rows,5);
    if(choice==4&&!page){dojo(parent,home);return;}
    if(choice==3)continue;
    if(choice<0||choice>=3)return;
    int i=choice+page;
    if(s->east_tech&(1u<<i)){message(parent,"습득한 기술입니다.");return;}
    if(i==5&&(s->east_tech&31)!=31){message(parent,"앞선 기술 다섯 가지를 완성하세요.");return;}
    FMT(text,"%s / 비용 %d 엘더",names[i],costs[i]);
    scene_say(parent,68+i*2,"동방 검술",text);
    const char *confirm[]={"습득","취소"};
    if(scene_select(parent,91,confirm,2)!=0)return;
    if(V(resource(0))<costs[i]){message(parent,"자금 부족");return;}
    V(resource(0))-=costs[i];s->east_tech|=1u<<i;return;
 }
}
