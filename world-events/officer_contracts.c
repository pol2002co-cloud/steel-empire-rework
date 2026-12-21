/* IDs 256..268 are dormant authored templates. A signed contract creates one
   native master companion, shared by the waiting and formation interfaces. */
static const char *officer_lines[]={
 "징집열차가 끊겼습니다. 신병을 포룸까지 데려왔으니, 다음에는 제가 이들을 지휘하게 해 주십시오.",
 "목책 너머로 적 보초의 교대 시간을 셌어요. 지도와 정찰병 한 명이면 길을 열 수 있어요.",
 "마지막 탄띠까지 남아서 철교를 지켰다. 이제 내 중대가 돌아갈 깃발이 필요하군.",
 "불발탄을 해체하다 보니 신관 소리만으로 탄종을 알아요. 제 사격 시범, 보시겠어요?",
 "부두에 갇힌 피란선은 다 빠졌소. 상륙대가 필요하면 내 배에 자리를 비워 두겠소.",
 "장갑판 뒤에 숨은 신병들에게 전진 신호를 가르쳤습니다. 다음 돌격은 제게 맡기세요.",
 "북문에 떨어진 포탄도 이 흉갑은 못 뚫었지. 내가 앞장서면 뒤따를 사람은 살릴 수 있어.",
 "기관의 공진을 측정했어요. 이 수첩을 야전에서 검증할 지휘권을 주시겠어요?",
 "편대가 구름 속에서 흩어졌지만 전원 귀환했어요. 다음 비행에는 당신의 표식을 달죠.",
 "진창에 빠진 선두차를 빼냈습니다. 궤도가 한 줄만 살아도 목적지까지 갑니다.",
 "폐차장에서 주운 엔진이 다시 뛰죠? 전장에서도 멈춘 기체를 깨울 수 있어요.",
 "교각은 폭우를 견뎠소. 이젠 포격을 견디는 진지를 짓겠소. 병사들과 함께 가게 해 주시오.",
 "정전된 역전 광장에서 노래를 시작했더니 피란 행렬이 다시 움직였어요. 무대는 어디든 좋아요."
};
static int officer_retired(u32 id){
 if(id<=14||id>277)return 0;
 EXRuntime *rt=exp_get(0);
 return rt&&(rt->save.retired[id/32]&(1u<<(id%32)));
}
static int officer_owned(u32 t,u32 id){
 if(officer_retired(id))return 1;
 u32 h=V(t+0x50a4c);if(!h)return 0;
 for(u32 n=V(h),i=0;n&&n!=h&&i<V(t+0x50a50);n=V(n),i++){
  u32 p=V(n+8);if(p&&V(p)==id)return 1;
 }
 return 0;
}
static u32 officer_template(u32 index){
 u32 m=V(0x4880e8),id=256+index;
 if(index>=13||!m||V(m)<id||!V(m+4))return 0;
 u32 p=V(m+4)+(id-1)*0x4e4;
 return V(p)==id&&V(p+0x38)==index+1?p:0;
}
static u32 sign_contract(u32 t,u32 row,u32 price){
 if(!t||!row||officer_owned(t,V(row)))return 0;
 u32 h=V(t+0x50a4c);
 if(!h||!V(h+4)||V(V(h+4))!=h||V(resource(0))<price)return 0;
 u32 node=((Allocate)0x450452)(12);if(!node)return 0;
 u32 p=((Allocate)0x450452)(0x4e4);
 if(!p){((Release)0x4500e6)(node);return 0;}
 for(int i=0;i<0x4e4;i+=4)V(p+i)=V(row+i);
 V(p+8)=3;V(p+4)=V(p+0x10)=V(p+0x14)=0;
 if(V(p)==277){
    u32 manager=V(0x4880ec);
    set_samurai(p);
    if(!manager||!((T2)0x4162b0)(manager,83,p+0xb4)){
        ((Release)0x4500e6)(p);((Release)0x4500e6)(node);return 0;
    }
 }
 u32 tail=V(h+4);V(node)=h;V(node+4)=tail;V(node+8)=p;
 V(tail)=node;V(h+4)=node;V(t+0x50a50)++;V(resource(0))-=price;
 return 1;
}
EXPORT u32 SC we_officer_hire(u32 t,u32 index){
 u32 row=officer_template(index);
 if(!row||!t||t!=town(1)||now()<index*5||officer_owned(t,256+index))return 0;
 return sign_contract(t,row,20000+index*5000);
}
static void officer_menu(u32 parent,u32 t){
 EXRuntime *rt=exp_get(1);
 for(int base=0;;){
  const char *choices[5];char lines[3][84];int n=13-base;if(n>3)n=3;
  u32 ids[13],candidates[5]={0};int count=0;
  for(int pinned=1;pinned>=0;pinned--)
   for(int i=0;i<13;i++)if(favorite(rt?&rt->save:0,256+i)==pinned)ids[count++]=i;
  for(int j=0;j<n;j++){
   u32 k=ids[base+j],p=officer_template(k);candidates[j]=p;
   FMT(lines[j],"%s / %s / %s",legacy_jobs[k+1],p?(const char *)(p+0x18):"자료 없음",
       officer_retired(256+k)?"계약 종료":officer_owned(t,256+k)?"계약 완료":now()<k*5?"도착 예정":V(resource(0))<20000+k*5000?"계약금 부족":"면담 가능");choices[j]=lines[j];
  }
  choices[n]="다음 명단";choices[n+1]="닫기";
  char caption[64];FMT(caption,"지휘관 영입 / 면담 후보  %d/5",base/3+1);
  int pick=roster_pick(parent,ART_GARRISON,choices,n+2,candidates,ROSTER_HIRE,caption);
  if(pick==ROSTER_REFRESH){base=0;continue;}
  if(pick<0||pick>n)return;
  if(pick==n){base=base+n<13?base+n:0;continue;}
  u32 k=ids[base+pick],p=officer_template(k);if(!p){message(parent,"인물 자료를 확인하세요.");return;}
  char line[210];const char *name=(const char *)(p+0x18);
  if(officer_retired(256+k)){scene_say(parent,35+k,name,"계약을 해지한 지휘관입니다.");continue;}
  if(officer_owned(t,256+k)){scene_say(parent,35+k,name,"이미 계약한 지휘관입니다.");continue;}
  if(now()<k*5){FMT(line,"도착까지 %d일. 포룸에 도착하면 이곳에서 면담할 수 있습니다.",k*5-now());scene_say(parent,35+k,name,line);continue;}
  scene_say(parent,35+k,name,officer_lines[k]);
  FMT(line,"%s Lv%d / 계약금 %d 엘더. 계약하면 포룸 대기 명단에서 군단장으로 임명할 수 있습니다.",legacy_jobs[k+1],V(p+0x48),20000+k*5000);
  scene_say(parent,35+k,name,line);
  const char *confirm[]={"계약 체결","보류"};
  if(scene_select(parent,35+k,confirm,2)==0)
   message(parent,we_officer_hire(t,k)?"계약 완료. 포룸 막사에서 편성하세요.":"계약하지 못했습니다. 포룸의 자금을 확인하세요.");
 }
}
static u32 officer_due(EXRuntime *rt){
 if(!officer_template(0)||!town(1))return 0;
 u32 latest=now()/5;if(latest>12)latest=12;
 return ((2u<<latest)-1)&~rt->save.officer_letters;
}
static int officer_arrivals(u32 parent,EXRuntime *rt){
 /* Batch letters on long-running saves into one visit to the office. */
 u32 newcomers=officer_due(rt);
 if(!newcomers)return 0;
 rt->save.officer_letters|=newcomers;
 int first=0,count=0;
 for(int i=0;i<13;i++)if((newcomers&(1u<<i))&&!officer_owned(town(1),256+i)){if(!count)first=i;count++;}
 if(!count)return 0;
 char line[128];FMT(line,"지휘관 %d명의 지원서가 도착했습니다. 포룸 주점 또는 관청에서 영입할 수 있습니다.",count);
 scene_say(parent,35+first,"포룸 인사국",line);return 1;
}

