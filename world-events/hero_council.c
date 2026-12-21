/* The seven places use 21 previously empty paired 3-bit fields in the
   non-district guard rows. No army, tavern or scene pointer is persisted. */
enum { HERO_CELLS=7 };
static unsigned char *cell_bytes(EXSave *s,int k){
    return k<5?s->guards[1]+3*k:s->guards[0]+10+(k-5)*3;
}
static u32 read_cell(EXSave *s,int k){
    unsigned char *p=cell_bytes(s,k);
    u32 x=0;
    for(int j=2;j>=0;j--)x=(x<<6)|(p[j]&7)|((p[j]&112)>>1);
    return x;
}
static void write_cell(EXSave *s,int k,u32 x){
    unsigned char *p=cell_bytes(s,k);
    for(int j=0;j<3;j++,x>>=6)p[j]=(x&7)|((x&56)<<1);
}
static int valid_prison(const EXSave *s){
 for(int i=0;i<8;i++)if(s->recruit_until[i]==ROAM_PRISON&&
     (!(s->prison&(1u<<i))||(s->contracts&(1u<<i))))return 0;
    u32 seen[8]={0};
    for(int k=0;k<HERO_CELLS;k++){
        u32 value=read_cell((EXSave *)s,k);
        if(!value)continue;
        u32 id=value&255,lv=(value>>8)&127,mask=1u<<(id%32);
        if(id<=14||id==30||!lv||lv>99||(value>>15)>6||
           ((s->retired[id/32]|seen[id/32])&mask))return 0;
        seen[id/32]|=mask;
    }
    return 1;
}
static int hero_count(EXSave *s){
    int n=0;for(int k=0;k<HERO_CELLS;k++)if(read_cell(s,k))n++;
    return n;
}
static int hero_held(EXSave *s,u32 id){
    for(int k=0;k<HERO_CELLS;k++)if((read_cell(s,k)&255)==id)return 1;
    return 0;
}
static int historic_id(u32 id){return id>14&&id<=255&&id!=30;}
static int out_of_service(EXSave *s,u32 id){
    return id>14&&id<=277&&(s->retired[id/32]&(1u<<(id%32)));
}
static u32 native_member(u32 t,u32 id){
    u32 h=t?V(t+0x50a4c):0;
    for(u32 n=h?V(h):0,a=0;n&&n!=h&&a<V(t+0x50a50);n=V(n),a++){
        u32 p=V(n+8);if(p&&V(p)==id)return p;
    }
    return 0;
}
static int missing_chief(EXSave *s,u32 id){
    return hero_held(s,id)||out_of_service(s,id)||native_member(town(1),id);
}
/* Intercept only player recruitment. New campaign initialization, lord
   changes and scripted dialogue with the historical actor use stock data. */
EXPORT u32 SC we_recruit_bar(u32 t,u32 id){
    if(id<=14||id>277||!t||V(t+4)!=1||!world()||t!=town(1))return 0;
    EXRuntime *rt=exp_get(0);
    return rt&&missing_chief(&rt->save,id);
}
static void withdraw_guest(u32 id){
    if(V(0x48cbac)&&V(0x48cbb0))((void(*)(u32))0x4351c0)(id);
}
static void candidate_add(EXRuntime *rt,u32 p,int faction,int chief){
    if(!p||!historic_id(V(p))||!ruler_model(V(p))||rt->prison_count>=81)return;
    if(!chief&&(!alive(p)||!V(p+0x38)||V(p+0x38)>13))return;
    u32 id=V(p),lv=V(p+0x48);
    if(chief&&lv<rt->prison_level)lv=rt->prison_level;
    u32 row=ruler_model(id);
    if(V(row+0x48)>lv&&V(row+0x48)<=99)lv=V(row+0x48);
    if(!lv)lv=1;if(lv>99)lv=99;
    for(u32 k=0;k<rt->prison_count;k++)if((rt->prison[k]&255)==id)return;
    rt->prison[rt->prison_count++]=id|(lv<<8)|((u32)faction<<15);
}
static void identify_foe(EXRuntime *rt,u32 player,u32 foe,int faction){
    if(rt->save.prefs&4)return;
    u32 home=V(foe+4);
    rt->prison_foe=foe;rt->prison_level=1;
    for(int j=0;j<81;j++){
        u32 p=V(foe+0x60+j*4);
        if(p&&alive(p)&&V(p+0x48)<=99&&V(p+0x48)>rt->prison_level)rt->prison_level=V(p+0x48);
    }
    /* Stock mercenary captains often are generic. A military victory at
       their actual headquarters is the only route to a noncombatant ruler. */
    if(faction<6&&home&&(V(foe+8)==home||V(player+8)==home)){
        u32 chief=we_native_lord(home,0);
        if(chief&&V(chief)==faction_chiefs[faction])candidate_add(rt,chief,faction,1);
    }
    candidate_add(rt,V(foe+0x34),faction,0);
    candidate_add(rt,V(foe+0x38),faction,0);
    for(int j=0;j<81;j++)candidate_add(rt,V(foe+0x60+j*4),faction,0);
}
/* One shared roll per real victory. A larger army must not get more rolls. */
static void commit_prisoner(EXRuntime *rt,u32 foe,int faction){
    if(!rt->prison_foe||foe!=rt->prison_foe)return;
    EXSave *s=&rt->save;
    u32 count=rt->prison_count,ordinary=rt->candidate,hero=0;
    rt->prison_foe=rt->prison_count=rt->candidate=0;
    if(s->prefs&4)return;
    for(u32 j=0;j<count;j++){
        u32 x=rt->prison[j];
        if((x>>15)==(u32)faction&&!missing_chief(s,x&255)){hero=x;break;}
    }
    if(!hero&&(!ordinary||faction>=6))return;
    if(exp_random(s)%100>=5)return;
    if(hero){
        int k=0;while(k<HERO_CELLS&&read_cell(s,k))k++;
        if(k>=HERO_CELLS)rt->prison_full=1;
        else {write_cell(s,k,hero);rt->prison_news=1;}
    }else{
        unsigned char *slot=s->captive[faction];
        for(int j=0;j<80&&slot[0];j++)slot=s->stockade[faction][j];
        if(slot[0]){s->alerts|=1u<<24;return;}
        slot[0]=ordinary&255;slot[1]=ordinary>>8;
    }
    s->alerts|=128;
}
static int hero_grade(u32 id,u32 row){
    if(V(row+0x54)&&V(row+0x58)&&V(row+0x38)>=1&&V(row+0x38)<=13)return V(row+0x38);
    for(int k=0;k<6;k++)if(faction_chiefs[k]==id){
        static const int jobs[]={9,10,2,7,9,4};return jobs[k];
    }
    return V(row+0x38)>=1&&V(row+0x38)<=13?V(row+0x38):1;
}
static int hero_join(u32 t,u32 row,u32 level,u32 fee){
    u32 job=hero_grade(V(row),row),base=ruler_model(job);
    if(!base||!sign_contract(t,row,fee))return 0;
    u32 p=V(V(V(t+0x50a4c)+4)+8);
    /* Some story-only NPCs have a portrait and dialogue, but zero HP.
       Give them class baselines before the game's ordinary level-ups. */
    if((int)V(p+0x54)<=0||(int)V(p+0x58)<=0||V(p+0x38)!=job){
        V(p+0x38)=job;V(p+0x44)=1u<<job;
        V(p+0x48)=1;V(p+0x4c)=0;
        for(int off=0x50;off<=0x70;off+=4)V(p+off)=V(base+off);
        if(!V(p+0x58))V(p+0x58)=70;
    }
    if(V(p+0x48)<level)((T2)0x415010)(V(0x4880e8),p,level-V(p+0x48));
    V(p+0x54)=V(p+0x58);
    withdraw_guest(V(p));
    return 1;
}
static void hero_board(u32 parent,EXRuntime *rt){
    EXSave *s=&rt->save;u32 t=town(1);
    int index[HERO_CELLS],n=0;
    for(int k=0;k<HERO_CELLS;k++)if(read_cell(s,k))index[n++]=k;
    if(!t||!n){message(parent,"고유 영웅 포로가 없습니다.");return;}
    for(int b=0;;){
        char line[3][100],title[100],why[240];const char *options[5];
        int count=n-b>3?3:n-b;
        for(int j=0;j<count;j++){
            u32 x=read_cell(s,index[b+j]),p=ruler_model(x&255);
            u32 lv=(x>>8)&127;
            u32 budget=V(resource(0)),fee=lv*5000;
            FMT(line[j],"%s Lv%d / %s %d",p?(const char*)(p+0x18):"기록 없음",lv,budget<fee?"부족":"계약",budget<fee?fee-budget:fee);options[j]=line[j];
        }
        options[count]=n>3?"다음 명단":"닫기";options[count+1]="닫기";
        int j=scene_select(parent,88,options,count+1+(n>3));
        if(n>3&&j==count){b=b+count>=n?0:b+count;continue;}
        if(j<0||j>=count)return;
        int k=index[b+j];u32 x=read_cell(s,k),id=x&255,p=ruler_model(id),level=(x>>8)&127,group=x>>15;
        if(!p||!level||level>99||group>6||!historic_id(id))return;
        u32 fee=level*5000;
        FMT(title,"%s / %s",(const char*)(p+0x18),legacy_jobs[hero_grade(id,p)]);
        FMT(why,"%s 출신 / Lv%d / 계약금 %d겔더\n영입하면 포룸 대기 명단에 합류합니다. 석방하면 계약 기회를 잃습니다.",group<6?town_name(raid_homes[group]):"적 정규군",level,fee);
        scene_say(parent,88,title,why);
        char contract[68];u32 funds=V(resource(0));
        if(funds<fee)FMT(contract,"계약금 %d겔더 부족",fee-funds);
        else FMT(contract,"영입 / 잔액 %d겔더",funds-fee);
        const char *ask[]={contract,"석방","보류"};
        int choice=scene_select(parent,88,ask,3);
        if(choice==0&&funds<fee){message(parent,"자금을 마련한 뒤 다시 협상하세요. 포로는 유지됩니다.");return;}
        if(choice==1){
            const char *confirm[]={"보류","석방 확정"};
            if(scene_select(parent,88,confirm,2)!=1)return;
        }else if(choice!=0)return;
        if(read_cell(s,k)!=x)return;
        if(!choice&&!hero_join(t,p,level,fee)){
            message(parent,"계약하지 못했습니다. 보유 자금과 영입 여부를 확인하세요. 포로는 유지됩니다.");return;
        }
        write_cell(s,k,0);nation_sync(rt);
        message(parent,choice?"석방했습니다.":"포룸 대기 명단에 합류했습니다. 군단 편성에서 배치하세요.");return;
    }
}
static void prison_menu(u32 parent,EXRuntime *rt){
    EXSave *s=&rt->save;
 int heroes=hero_count(s),soldiers=soldier_count(s),captains=roaming_count(s);
 if(!heroes&&!soldiers&&!captains){
  message(parent,s->prefs&4?"포로가 없습니다. 일반·영웅 포획은 꺼져 있습니다. 떠돌이 지휘관은 격파 시 수감됩니다.":"포로가 없습니다. 떠돌이 지휘관은 격파 시 수감되며 일반·영웅 포획 확률은 5%입니다.");
        return;
    }
 char h[56],c[56],r[56],all[56],warning[180];
    FMT(h,"고유 영웅 포로 %d/7",heroes);
    FMT(c,"일반 포로 %d명",soldiers);
 FMT(r,"떠돌이 지휘관 %d명",captains);
 FMT(all,"전원 석방 / %d명",heroes+soldiers+captains);
    const char *opts[5];int n=0;
    if(heroes)opts[n++]=h;
    if(soldiers)opts[n++]=c;
 if(captains)opts[n++]=r;
 if((heroes||captains)&&soldiers)opts[n++]="일반 포로만 석방";
    int everyone=n;
 opts[n++]=all;if(n<5)opts[n++]="닫기";
    int k=scene_select(parent,88,opts,n);
    if(k<0||k>everyone)return;
    if(opts[k]==h){hero_board(parent,rt);return;}
    if(opts[k]==c){captives(parent,s);return;}
 if(opts[k]==r){negotiate(parent,s,1);return;}
    int release_heroes=k==everyone?heroes:0;
 int release_captains=k==everyone?captains:0;
 if(k!=everyone)FMT(warning,"일반 포로 %d명만 석방할까요? 나머지 %d명은 남습니다.",soldiers,heroes+captains);
 else if(captains)FMT(warning,"포로 %d명을 모두 석방할까요? 떠돌이 지휘관 %d명만 포룸 주점에 90일간 남습니다.",soldiers+heroes+captains,captains);
    else FMT(warning,"포로 %d명을 모두 석방할까요? 이번 영입 기회를 포기합니다.",soldiers+heroes);
    scene_say(parent,88,"석방 확인",warning);
    const char *confirm[]={"보류","석방 확정"};
 if(scene_select(parent,88,confirm,2)!=1||heroes!=hero_count(s)||soldiers!=soldier_count(s)||captains!=roaming_count(s))return;
 if(release_captains)for(int i=0;i<8;i++)if(s->recruit_until[i]==ROAM_PRISON)release_company(s,i);
    memset(s->captive,0,sizeof(s->captive));
    memset(s->stockade,0,sizeof(s->stockade));
    s->alerts&=~(1u<<24);
    if(release_heroes){
        for(int i=0;i<HERO_CELLS;i++)write_cell(s,i,0);
        nation_sync(rt);
    }
    if(!hero_count(s)){rt->prison_news=rt->prison_full=0;s->alerts&=~128u;}
 if(release_captains)FMT(warning,"%d명 석방. 떠돌이 지휘관은 90일 안에 포룸 주점 주인에게 문의하세요.",soldiers+release_heroes+captains);
 else FMT(warning,"포로 %d명을 석방했습니다.",soldiers+release_heroes);
    message(parent,warning);
}
