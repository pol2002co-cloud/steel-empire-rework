/* Sovereignty. World town numbers and historical country IDs come from
   town.dat. Row zero has no town, and is never a custom militia roster.
   Use one byte per nation, respecting both old nibble checks. */
enum { NS_RULE=1, NS_SETTLED=2, NS_PAID=4, NS_WIN=16, NS_LOST=32,
       NS_NEWS=48, NS_FIGHT=64, NS_COUNT=10 };
typedef struct {
    unsigned char capital,last,goal,rank,profile,level;
    const char *title;
    const char *story;
} Realm;
static const Realm realms[NS_COUNT]={
 {2,6,6,1,32,45,"왕국의 동쪽 길","라이트웨이브의 마차가 다시 왕도로 향합니다."},
 {7,15,12,1,33,50,"악티움의 통행증","대공의 역참에 새 통행증이 도착했습니다."},
 {16,18,17,1,40,52,"언더힐 수비 협약","언덕 아래 세 마을이 공동 경비에 서명했습니다."},
 {19,24,20,2,34,60,"카푸아의 봉인","왕실 문서고를 개방하고 새 칙령을 공표했습니다."},
 {27,30,26,2,39,85,"베른 복구단","흑철군이 떠난 자리에 공국의 복구단이 들어섰습니다."},
 {31,34,33,1,37,62,"우티카의 상인회","상인회가 봉쇄를 풀고 교역을 재개했습니다."},
 {40,45,41,2,39,80,"제국의 옛 인장","펠라에서 회수한 인장으로 새 통치 문서를 봉했습니다."},
 {46,52,47,2,36,68,"렛삼의 맹세","왕실 호위대가 렛삼 성문에서 새 영주에게 충성을 맹세했습니다."},
 {53,56,54,2,38,78,"칼라코스 재건","깽디쉬의 흔적을 지우고 해방 도시 대표단을 맞았습니다."},
 {57,62,59,2,37,74,"빅하버의 등대","밤바다에 등대가 켜지고 피난 선단이 돌아왔습니다."}
};
static __attribute__((noinline)) const Realm *realm_at(int i){return realms+i;}
static int realm_index(u32 id){
    if(id<2||id>62||id==28)return -1;
    for(int i=0;i<NS_COUNT;i++)if(id<=realms[i].last)return i;
    return -1;
}
static const char *nation_name(int i){
    u32 p=V(0x4609ac+4*(i+2));
    return p?(const char*)p:"현지 정부";
}
static int nation_script(int i){
    return (i==4&&G(11)>0&&G(11)<10)||(i==6&&G(8)>0&&G(8)<10)||
           (i==8&&G(10)>0&&G(10)<10);
}
static u32 ruler_model(u32 id){
    u32 m=V(0x4880e8);
    if(!m||!id||id>V(m)||!V(m+4))return 0;
    u32 p=V(m+4)+(id-1)*0x4e4;
    return V(p)==id?p:0;
}
static u32 national_commander(u32 t){
    for(int j=0;t&&j<15;j++){
        u32 a=V(t+0x50654+4*j);
        if(army_ok(a)&&V(a+8)==t&&V(a+0x18)<3&&
           (V(a+0x18)!=2||V(a+0x20)))return a;
    }
    return 0;
}
static int rival_faction(u32 group){
    for(int k=0;k<6;k++)if(group==raid_homes[k]-51)return k;
    return -1;
}
static int occupying_force(u32 t,const EXSave *s){
    if(s->fallen==V(t+4)&&s->invader&&s->invader<=6&&s->former)return s->invader-1;
    int k=rival_faction(V(t+8));
    if(k>=0)return k;
    if(!(V(t+0x10)&1))return -1;
    for(int j=0;j<15;j++){
        u32 a=V(t+0x50654+4*j);
        if(a&&V(a+8)==t&&V(a+0x1c)&&(k=rival_faction(V(a)))>=0)return k;
    }
    return -1;
}
static u32 appointed_leader(u32 a){
    u32 p=a?V(a+0x34):0;
    u32 model=p&&V(p+8)==3?ruler_model(V(p)):0;
    return model?model:ruler_model(14);
}
/* Never remove a local resident to install a foreign ruler. Retain the
   native resident separately for the stock writer and SetLord. Template
   records belong to the character manager, never a field army. */
static u32 original_lord(u32 t,LordSeat *seat){
    u32 lord=seat->resident,head=V(t+0x50a4c);
    if(!lord||!head)return lord;
    for(u32 node=V(head),n=0;node&&node!=head&&n<V(t+0x50a50);n++,node=V(node))
        if(V(node+8)==lord)return lord;
    return 0;
}
static void restore_lord(u32 t,LordSeat *seat){
    if(seat->town==t&&seat->acting&&V(t+0xa0)==seat->acting){
        V(t+0xa0)=original_lord(t,seat);
        if(V(t+0x509b0)==seat->acting)V(t+0x509b0)=V(t+0xa0);
        V(t+0x509a4)=V(t+8);
    }
    memset(seat,0,sizeof(*seat));
}
EXPORT u32 SC we_native_lord(u32 t,u32 mode){
    if(!t)return 0;
    u32 id=V(t+4);
    EXRuntime *rt=id>1&&id<=71?exp_get(0):0;
    LordSeat *seat=rt?&rt->seats[id]:0;
    if(seat&&seat->town==t&&seat->acting&&seat->acting==V(t+0xa0)){
        if(mode==2)return seat->owner;
        if(!mode)return original_lord(t,seat);
        restore_lord(t,seat);
    }
    return mode==2?V(t+8):V(t+0xa0);
}
static void apply_lord(EXRuntime *rt,u32 t,u32 model,u32 owner){
    LordSeat *seat=&rt->seats[V(t+4)];
    if(!model){
        if(seat->town)restore_lord(t,seat);
        return;
    }
    if(seat->town!=t||!seat->acting||V(t+0xa0)!=seat->acting){
        seat->town=t;seat->resident=V(t+0xa0);
    }
    seat->owner=owner;seat->acting=model;
    V(t+0xa0)=model;V(t+0x509b0)=model;V(t+0x509a4)=owner;
}
static void nation_reset(EXRuntime *rt){
    u32 w=world();
    if(w&&rt->world==w)for(int j=0;j<100;j++){
        u32 a=V(w+0x23c+j*4),t=a?V(a+0x7c):0;
        if(t&&V(t+4)>1&&V(t+4)<=71)restore_lord(t,&rt->seats[V(t+4)]);
    }
    memset(rt->seats,0,sizeof(rt->seats));
}
static int nation_battle(const EXSave *s){
    for(int i=0;i<NS_COUNT;i++)if(s->guards[0][i]&NS_FIGHT)return i+1;
    return 0;
}
static void nation_end(EXSave *s,u32 result){
    int i=nation_battle(s)-1;if(i<0)return;
    unsigned char *q=s->guards[0]+i;
    *q=(*q&NS_PAID)|(result==3?NS_RULE|NS_WIN:NS_LOST);
}
static int nation_pending(const EXSave *s){
    for(int i=0;i<NS_COUNT;i++)if(s->guards[0][i]&NS_NEWS)return 1;
    return 0;
}
static int realm_clear(EXSave *s,u32 t,int i){
    return t&&country(t)==i+2&&!(V(t+0x10)&1)&&s->fallen!=V(t+4);
}
static u32 nation_bonus(int i){return realms[i].level*10000u;}
static u32 acting_regent(EXRuntime *rt,int faction){
    u32 p=PTR(rt->regent[faction]),row=ruler_model(30);
    if(!row)return 0;
    if(!V(p)){
        memcpy((void*)p,(const void*)row,0x4e4);
        const char *name[]={"블랙파워 부관","화이트저스 부관","블랙크로우 부관","아이언메이스 부관","레이크데빌 부관","볼라이트닝 부관"};
        FMT((char*)(p+0x18),"%s",name[faction]);
    }
    return p;
}
static const char *realm_lock(const EXSave *,int);
static void nation_sync(EXRuntime *rt){
    u32 w=world();if(!w||rt->raid_battle||V(0x4880e0))return;
    EXSave *s=&rt->save;
    u32 monarch[NS_COUNT]={0};
    if(G(94)==0x43504e31u)
        for(int k=0;k<6;k++)if(G(96)&(1u<<k))s->siege[k]=3;
    for(int i=0;i<NS_COUNT;i++){
        unsigned char *q=s->guards[0]+i;
        if(*q&(NS_PAID|NS_RULE))s->siege[6+i]=3;
        if(nation_script(i))continue;
        int automatic=!(*q&NS_RULE);
        if(automatic&&(s->siege[6+i]!=3||realm_lock(s,i)))continue;
        const Realm *r=realm_at(i);u32 t=town(r->capital);
        if(!t)continue;
        u32 a=national_commander(t);
        if(!s->crown||!a||!realm_clear(s,t,i)){
            if(automatic)continue;
            *q=(*q&NS_PAID)|NS_LOST;
            continue;
        }
        monarch[i]=appointed_leader(a);
        if(automatic){
            if(!monarch[i])continue;
            *q=(*q&NS_PAID)|NS_RULE|NS_WIN;
        }
        if(!(*q&NS_SETTLED)&&realm_clear(s,town(r->goal),i)&&s->militia[r->goal]>=r->rank){
            if(!(*q&NS_PAID))bank_reward(s,nation_bonus(i));
            *q=NS_RULE|NS_SETTLED|NS_PAID|NS_NEWS;
        }
    }
    for(int j=0;j<100;j++){
        u32 actor=V(w+0x23c+j*4),t=actor?V(actor+0x7c):0;
        if(!t)continue;
        u32 id=V(t+4),model=0,owner=0;
        if(id<=1||id>71)continue;
        int i=realm_index(id);
        if(i>=0&&!nation_script(i)){
            int k=occupying_force(t,s);
            if(k>=0){
                
                owner=raid_homes[k]-51;
                model=missing_chief(s,faction_chiefs[k])?acting_regent(rt,k):ruler_model(faction_chiefs[k]);
            }else if(monarch[i]&&(id==realms[i].capital||(s->guards[0][i]&NS_SETTLED))&&realm_clear(s,t,i)){
                model=monarch[i];owner=1;
            }
        }else if(id>=63){
            int k=rival_faction(id-51);
            if(k>=0&&G(94)==0x43504e31u&&(G(96)&(1u<<k))&&V(t+0xa0)){
                u32 gov=available_governor(s->governor[k]);
                model=gov?ruler_model(V(gov)):0;
                if(!model)model=appointed_leader(national_commander(t));
                owner=1;
            }else if(k>=0&&missing_chief(s,faction_chiefs[k])){
                u32 resident=we_native_lord(t,0);
                if(resident&&V(resident)==faction_chiefs[k]){model=acting_regent(rt,k);owner=id-51;}
            }
        }
        apply_lord(rt,t,model,owner);
    }
}
static const char *realm_lock(const EXSave *s,int i){
    if(!s->crown)return "포룸에서 제국을 먼저 선포하세요.";
    if(i==4&&axeros_stage(s)<3)return "흑철 용병단 탈환전에서 에포소스까지 되찾으세요.";
    if(i==6&&nation_script(i))return "카란토에서 그락쿠스형제 사건을 마무리하세요.";
    if(i==8&&G(10)!=10)return "깽디쉬박사 사건을 끝내고 샤르데나 왕실을 복원하세요.";
    if(nation_script(i))return "최후의 결전이 진행 중입니다. 원작 사건이 끝나면 통치할 수 있습니다.";
    return 0;
}
static int nation_news(u32 parent,EXSave *s){
    for(int i=0;i<NS_COUNT;i++){
        unsigned char *q=s->guards[0]+i;
        int n=*q&NS_NEWS;if(!n)continue;
        *q&=~NS_NEWS;
        const Realm *r=realm_at(i);char text[300];
        if(n==NS_NEWS)FMT(text,"%s %s의 통치권을 확보했습니다. 최초 안정화 포상은 %d만 겔더로 한 번만 지급됩니다.",r->story,nation_name(i),r->level);
        else if(n==NS_WIN)FMT(text,"%s의 영주가 교체됐습니다. 수도에 전투군단을 남기고 %s에 수비대 %d단계를 확보하세요.",town_name(r->capital),town_name(r->goal),r->rank);
        else FMT(text,"%s 통치권을 확보하지 못했거나 잃었습니다. 현지 영주에게 권한이 돌아갑니다.",town_name(r->capital));
        scene_say(parent,n==NS_LOST?82:80,r->title,text);return 1;
    }
    return 0;
}
static const char *lord_name(u32 t){
    u32 p=t?V(t+0xa0):0;
    return p&&*(unsigned char*)(p+0x18)?(const char*)(p+0x18):"공석";
}
/* Native formations fight first. Only the unopposed branch launches these
   reserve waves. Store won gates only; a retreat cannot cost previous wins. */
static int siege_index(u32 t){
    if(!t)return -1;
    u32 id=V(t+4);
    if(id>62)return raid_faction(id);
    int i=realm_index(id);
    return i>=0&&realms[i].capital==id&&country(t)==i+2?6+i:-1;
}
static int siege_id(int k){return k<6?raid_homes[k]:realms[k-6].capital;}
static int siege_stage(const EXSave *s,int k){
    if(k<0||k>=16)return 0;
    if(k<6){
        if(G(94)==0x43504e31u&&(G(96)&(1u<<k)))return 3;
    }else{
        if(s->guards[0][k-6]&(NS_RULE|NS_PAID))return 3;
        if(k==10&&axeros_stage(s)==3)return 3;
        if(k==12&&G(88)==0x494d5032u&&(G(89)&32)&&town_actor(40)&&!V(town_actor(40)+0x14))return 3;
    }
    return s->siege[k]>3?3:s->siege[k];
}
static const char *siege_next(const EXSave *s,int k){
    static const char *const labels[]={"외곽 방어선","성문 돌파","최종 수비대","입성 가능"};
    return labels[siege_stage(s,k)];
}
static void siege_end(EXRuntime *rt,u32 result){
    u32 k=rt->siege_front-1;
    rt->siege_front=0;
    if(k>=16)return;
    if(result==3&&rt->save.siege[k]<3)rt->save.siege[k]++;
    rt->siege_report=k+1;
}
static void siege_launch(u32 parent,EXRuntime *rt,int k,u32 a){
    static const unsigned char forces[16][3]={
        {25,22,21},{33,25,36},{24,34,37},{34,26,36},{35,28,30},{27,37,38},
        {32,33,34},{33,34,36},{40,34,37},{34,36,38},{36,38,39},
        {33,37,38},{36,38,39},{34,36,39},{36,38,39},{34,37,39}};
    static const unsigned char hq_level[]={95,74,70,82,90,86};
    EXSave *s=&rt->save;
    int stage=siege_stage(s,k);
    if(stage>=3||!combat_ready()||!army_ok(a))return;
    int level=k<6?hq_level[k]:realms[k-6].level+10;
    level-=(2-stage)*7;
    int profile=forces[k][stage];
    char fight[120],tip[96];
    FMT(fight,"%s / %d단계 %s Lv%d",town_name(siege_id(k)),stage+1,siege_next(s,k),level);
    FMT(tip,"제%d군단 / %d단계 돌파 · 후퇴해도 유지",V(a+0x14),stage);
    const char *choices[]={fight,"정비 후 재도전",tip};
    int choice=scene_select(parent,ART_GARRISON,choices,3);
    if(choice==2){
        message(parent,"세 방어선을 차례로 격파한 뒤 입성하세요. 매번 다른 군단으로 도전할 수 있습니다.");
        return;
    }
    if(choice!=0||!combat_ready()||!army_ok(a)||siege_stage(s,k)!=stage)return;
    rt->siege_front=k+1;rt->siege_report=0;
    s->raid_fighting=rt->raid_battle=1;
    if(!((F2)A_BATTLE)(a,profile*256+level)){
        rt->siege_front=s->raid_fighting=rt->raid_battle=0;
        message(parent,"공성 준비에 실패했습니다. 군단장과 부대 편성을 확인하세요.");
    }
}
static int siege_report(u32 parent,EXRuntime *rt){
    int k=rt->siege_report-1;
    rt->siege_report=0;
    if(k<0||k>=16)return 0;
    int id=siege_id(k),stage=siege_stage(&rt->save,k);
    if(stage==3&&national_commander(town(id)))return 1;
    char row[112];
    FMT(row,"%s %d/3 / %s",town_name(id),stage,stage==3?"입성할 군단 선택":siege_next(&rt->save,k));
    const char *opts[]={row,"나중에 / 공성 진척 유지"};
    if(scene_select(parent,ART_GARRISON,opts,2)==0){
        u32 a=k<6?0:national_commander(town(id));
        if(a&&stage<3)siege_launch(parent,rt,k,a);
        else order_city_move(parent,id,1,0,0);
    }
    return 1;
}
static int guide_blockers(int faction,unsigned char *ids);
EXPORT u32 SC we_siege_arrive(u32 parent,u32 a,u32 t){
    if(!a||V(a)!=1||V(a+0x18)>=3)return 0;
    int k=siege_index(t);
    /* Caranto and Eposos have dedicated, story-owned garrisons. */
    if(k<0||k==10||k==12)return 0;
    if(k>=6&&(nation_script(k-6)||(k==14&&G(10)!=10)))return 0;
    EXRuntime *rt=exp_get(1);
    if(!rt)return 1;
    EXSave *s=&rt->save;
    if(siege_stage(s,k)==3){s->siege[k]=3;return 0;}
    if(!combat_ready()||(G(82)&AUTO_BUSY))return 1;
    G(82)|=AUTO_BUSY;
    unsigned char ids[62];
    if(k<6&&guide_blockers(k,ids))
        message(parent,"이 용병단의 점령 도시부터 해방하세요. F8 > 다음 목표 > 제국 > 본거지에서 찾을 수 있습니다.");
    else siege_launch(parent,rt,k,a);
    G(82)&=~AUTO_BUSY;
    return 1;
}
static int realm_victory(EXSave *s,int i){return siege_stage(s,6+i)==3;}

static void national_council(u32 parent,EXRuntime *rt,int i){
    const Realm *r=realm_at(i);EXSave *s=&rt->save;
    u32 t=town(r->capital);if(!t)return;
    unsigned char *q=s->guards[0]+i;
    char line[260];
    const char *reason=realm_lock(s,i);
    if(reason){scene_say(parent,81,nation_name(i),reason);return;}
    if(*q&NS_RULE){
        if(*q&NS_SETTLED){
            FMT(line,"%s의 영주 %s. 수도에 전투군단을 남기세요. 빼앗긴 도시는 탈환하면 복귀합니다.",town_name(r->capital),lord_name(t));
            scene_say(parent,ART_GARRISON,nation_name(i),line);return;
        }
        FMT(line,"%s에 주둔군을 남기고 %s에 다른 군단을 보내세요. 현지 수비대 %d/%d단계. 최초 포상 %d만 겔더.",
            town_name(r->capital),town_name(r->goal),s->militia[r->goal],r->rank,r->level);
        scene_say(parent,ART_GARRISON,r->title,line);
        const char *act[]={"목표 도시로 이동","닫기"};
        if(scene_select(parent,ART_GARRISON,act,2)==0)order_city_move(parent,r->goal,1,0,0);
        return;
    }
    u32 a=national_commander(t);
    if(!realm_clear(s,t,i)||!a||!appointed_leader(a)){
        FMT(line,"%s에 전투군단을 보내세요. %s. 승리 후 입성해 주둔해야 영주를 임명할 수 있습니다.",
            town_name(r->capital),!realm_clear(s,t,i)?"주둔 중인 적부터 격파하세요":siege_next(s,i+6));
        scene_say(parent,ART_GARRISON,r->title,line);
        const char *act[]={"수도로 출격","닫기"};
        if(scene_select(parent,ART_GARRISON,act,2)==0)order_city_move(parent,r->capital,1,0,0);
        return;
    }
    if(!combat_ready()||nation_battle(s))return;
    if(!realm_victory(s,i)){siege_launch(parent,rt,6+i,a);return;}
    FMT(line,"%d군단 / 영주 %s / 최초 포상 %d만 겔더. 수도에 전투군단을 남기세요.",
        V(a+0x14),(const char*)(appointed_leader(a)+0x18),r->level);
    scene_say(parent,81,nation_name(i),line);
    const char *opts[]={"기존 승전 인정 / 영주 임명","보류"};
    if(scene_select(parent,81,opts,2)!=0||!combat_ready()||realm_lock(s,i)||
       !realm_clear(s,t,i)||national_commander(t)!=a||(*q&NS_RULE)||nation_battle(s))return;
    *q=(*q&NS_PAID)|NS_FIGHT;
    nation_end(s,3);nation_sync(rt);nation_news(parent,s);
}
static void imperial_atlas(u32 parent,EXRuntime *rt);
static void nation_menu(u32 parent,EXSave *s){
    EXRuntime *rt=exp_get(0);if(!rt||s!=&rt->save)return;
    nation_sync(rt);
    if(parent&&V(parent+0x14)&&V(0x487738)&&V(0x487f3c)){
        imperial_atlas(parent,rt);
        return;
    }
    /* Text fallback for hosts with no modal surface or input manager. */
    for(int b=0;;b=(b+3)%12){
        const char *opts[5];char labels[4][100];int count=b==9?1:3;
        for(int j=0;j<count;j++){
            int i=b+j;unsigned char q=s->guards[0][i];
            const Realm *r=realm_at(i);
            if(realm_lock(s,i))FMT(labels[j],"%s / %s",town_name(r->capital),s->crown?"사건 대기":"제국 선포 필요");
            else if(q&NS_SETTLED)FMT(labels[j],"%s / 통치 완료",town_name(r->capital));
            else if(q&NS_RULE)FMT(labels[j],"%s / %s 수비 %d/%d",town_name(r->capital),town_name(r->goal),s->militia[r->goal],r->rank);
            else FMT(labels[j],"%s / %s %d/3",town_name(r->capital),siege_next(s,6+i),siege_stage(s,6+i));
            opts[j]=labels[j];
        }
        FMT(labels[3],"다음 국가 %d/4",1+b/3);opts[count]=labels[3];opts[count+1]="닫기";
        int k=scene_select(parent,80,opts,count+2);
        if(k==count)continue;
        if(k>=0&&k<count)national_council(parent,rt,b+k);
        return;
    }
}
