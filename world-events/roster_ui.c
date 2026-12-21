/* Roster rows use the original selector's modal loop, hit rectangles,
   number keys and cancellation. Caller arrays never outlive the modal. */
static int roster_pick(u32 parent,int scene,const char **labels,int count,const u32 *actors,int armies,const char *title){
 if(count<1||count>5||!actors)return -1;
 EXRuntime *rt=exp_get(1);
 if(!rt)return scene_select(parent,scene,labels,count);
 RosterView view={actors,count,armies,title,&rt->save,0,0};
 u32 old=rt->roster;rt->roster=PTR(&view);
 int choice=scene_select(parent,scene,labels,count);
 rt->roster=old;
 if(view.changed)return ROSTER_REFRESH;
 return choice;
}
static int roster_jobs(u32 parent,int scene,const char **names,int n,const int *jobs,int rows,const char *title){
 u32 actors[5]={0};
 for(int i=0;i<rows;i++)actors[i]=class_record(V(0x4880e8),jobs[i]);
 return roster_pick(parent,scene,names,n,actors,2,title);
}
static const char *roster_blocked(u32 a,int post){
 if(V(a+4)==2||V(a+0x10)>=10)return "파견 중 / 귀환 후 선택";
 if(!alive(a))return "활동 불가";
 if(V(a+0x10)){
   u32 info[5]={0,0,0,1,V(a+0x10)},army=resolve_army(info);
   if(army&&V(army+8)==town(1))return "군단 배치 중 / 편성 해제 후 선택";
   return "군단 배치 · 출격 중 / 귀환 후 편성 해제";
 }
 if(V(a+0x14))return "보직 배정 중 / 해임 후 선택";
 if(!post&&!exp_free(town(1),a))return "파견 조건 미충족";
 return 0;
}
/* Select only actors in the original native list, even after sorting. */
static u32 roster_candidates(u32 parent,u32 head,u32 current,int post){
 if(!head)return 0;
 EXRuntime *rt=exp_get(1);
 u32 people[278];int count=0,base=0,first=1;
 for(;;){
   if(!count){
     for(int pass=0;pass<4;pass++){
       for(u32 node=V(head),steps=0;node&&node!=head&&steps<1000&&count<278;node=V(node),steps++){
         u32 a=V(node+8);
         if(!a||(!post&&V(a+8)!=3))continue;
         int pin=favorite(rt?&rt->save:0,favorite_id(a,0));
         if(pass!=(pin?0:2)+(roster_blocked(a,post)!=0))continue;
         if(first&&a==current)base=(count/3)*3;
         people[count++]=a;
       }
     }
     if(!count){message(parent,"배치할 수 있는 대기 인물이 없습니다.");return 0;}
     if(favorite(rt?&rt->save:0,favorite_id(people[0],0)))base=0;
     first=0;
   }
   u32 actors[5]={0};const char *labels[5];char caption[3][96],title[82];
   int n=count-base>3?3:count-base;
   if(post)FMT(title,"%s / 후보 %d명  %d/%d",(const char *)V(0x46b4e4+post*4),count,1+base/3,(count+2)/3);
   else FMT(title,"파견대장 선택 / 후보 %d명  %d/%d",count,1+base/3,(count+2)/3);
   for(int k=0;k<n;k++){
      u32 a=actors[k]=people[base+k];
      FMT(caption[k],"%s기량 %d / 회피 %d / 사기 %d",a==current?(post?"현재 선택 / ":"추천 / "):"",V(a+0x70),V(a+0x64),V(a+0x68));
      const char *reason=roster_blocked(a,post);
      labels[k]=reason?reason:caption[k];
   }
   labels[n]=count>3?"다음 후보":"취소";labels[n+1]="이전 후보";
   int pick=roster_pick(parent,-1,labels,n+1+(count>3),actors,ROSTER_SORT,title);
   if(pick==ROSTER_REFRESH){base=count=0;continue;}
   if(pick>=0&&pick<n){
     if(roster_blocked(actors[pick],post))continue;
     return actors[pick];
   }
   if(count<=3||pick<0)return 0;
   if(pick==n)base=base+n<count?base+n:0;
   else if(pick==n+1)base=base?base-3:((count-1)/3)*3;
   else return 0;
 }
}
EXPORT u32 SC we_roster_post(u32 parent,u32 list,u32 post){
 if(!list||!parent||post<1||post>24)return 0;
 u32 current=((u32 (TC *)(u32))0x410140)(list);
 if(post>18)return current;
 u32 chosen=roster_candidates(parent,V(list+0x2c),current,post);
 if(!chosen||V(chosen+4)||V(chosen+0x10)||V(chosen+0x14))return 0;
 ((u32 (TC *)(u32,u32))0x410170)(list,chosen);
 return ((u32 (TC *)(u32))0x410140)(list)==chosen?chosen:0;
}
static int roster_size(RosterView *v,int i){return v->actors[i]?79:32;}
static void roster_toggle(u32 dialog,RosterView *v,u32 id){
 if(!v->save||!id||id>277||!V(dialog+0x28))return;
 v->save->favorites[id/32]^=1u<<(id%32);
 if(v->army==ROSTER_SORT||v->army==ROSTER_HIRE){
   /* Recompute the full list, not just the visible page. The original
      modal returns cancel, so a click on the star cannot issue an order. */
   v->changed=1;V(dialog+0x2c)=(u32)-1;V(dialog+0x28)=0;
 }
}
static int roster_key(u32 dialog,u32 keys){
 RosterView *v=(RosterView *)V(dialog+0x44);
 for(int i=0;v&&i<v->count&&i<4;i++){
   u32 id=favorite_id(v->actors[i],v->army);
   if(id&&((T2)0x406390)(keys,'6'+i,1)){roster_toggle(dialog,v,id);return 1;}
 }
 return 0;
}
static void TC roster_mouse(u32 button,u32 event){
 u32 d=V(button+0x18),flags=V(event+0x14),i=V(button+0x30)&0xffff;
 RosterView *v=(RosterView *)V(d+0x44);
 int star=V(event)>=427&&V(event)<556&&V(event+4)>=47&&V(event+4)<73;
 if(flags&2)v->star_down=star;
 if((flags&4)&&(v->star_down||star)){
   int toggle=star&&v->star_down&&V(0x4880e0)==button;
   v->star_down=0;
   V(button+0x40)=V(button+0x44)=0;
   V(0x4880e0)=0;
   if(toggle&&i<(u32)v->count)roster_toggle(d,v,favorite_id(v->actors[i],v->army));
   return;
 }
 ((T1)0x40e980)(button,event);
}
static const u32 roster_button[]={0x40fb20,0x40eb80,0x40ea50,PTR(roster_mouse),0x44fb10};
static void roster_setup(u32 d,RosterView *v,const u32 *buttons){
 V(d+0x40)=ROSTER;V(d+0x44)=PTR(v);V(d+0x3c)=PTR(v->title);
 int y=34;u32 keys=V(0x487f3c);
 if(keys)((T2)0x406390)(keys,27,1);
 for(int i=0;i<v->count;i++){
   int h=roster_size(v,i);
   ((CmdRect)0x413700)(buttons[i],10,y,564,h-2);
   if(i<4&&favorite_id(v->actors[i],v->army)){
     V(buttons[i])=PTR(roster_button);
     if(keys)((T2)0x406390)(keys,'6'+i,1);
   }
   if(keys){((T2)0x406390)(keys,'1'+i,1);V(buttons[i]+0x38)='1'+i;}
   y+=h;
 }
 int h=y+27;
 ((CmdRect)0x413700)(d,28,(480-h)/2,584,h);
 V(d)=PTR(cmd_table);
}
/* Portrait handles are rebuilt by the original loader. Decode only the
   small 68x72 RLE frame from the current process, never saved offsets. */
static void roster_face(CmdPanel *p,int x,int y,u32 a){
 cmd_box(p,x-1,y-1,70,74,89);
 u32 f=V(a+0xa8);
 if(!f||V(f)!=68||V(f+4)!=72){cmd_sprite(p,x+24,y+26,PIC_PERSON);return;}
 for(int j=0;j<72;j++){
   u32 row=f+16+4*j,offset=V(row);if(offset>16384)continue;
   const unsigned char *src=(const unsigned char *)(row+offset);
   int yy=y+j+p->y;
   if(yy<p->t||yy>=p->b)continue;
   int at=0;
   for(int count=0;at<68&&count<68;count++){
     int op=*src++;if(op<=1)break;
     int len=op&63;if(!len||len>68-at)break;
     if(op&128){
       for(int i=0;i<len;i++){
         int xx=p->x+x+at+i;
         if(xx>=p->l&&xx<p->r&&src[i])p->bits[yy*p->pitch+xx]=src[i];
       }
       src+=len;
     }
     at+=len;
   }
 }
}
static void roster_abilities(CmdPanel *p,int x,int y,u32 a,u32 offset){
 static const char *const names[]={"격려","회복","질타","노호","현혹","저력","저격","재생","행운","댄스","정비","건축","과학"};
 int first=offset==0x7c?0:5,used=0;
 cmd_text(p,x,y,first?"특성":"지휘",4,first?80:210);
 for(int i=0;i<(first?8:5);i++)if(V(a+offset)&(1u<<i)){
   if(used==4){cmd_text(p,x+151,y,"+",1,209);break;}
   cmd_text(p,x+33+used*30,y,names[first+i],4,208);used++;
 }
 if(!used)cmd_text(p,x+33,y,"-",1,145);
}
static void roster_star(CmdPanel *p,int y,int i,u32 id,int pinned,int hot){
 static const u16 star[]={0x40,0x40,0xe0,0xe0,0x1fff,0xffe,0x7fc,0x3f8,0x3f8,0x7fc,0x77c,0x70e,0x402};
 int ink=pinned?209:hot?208:80;
 cmd_box(p,437,y+47,129,26,pinned||hot?ink:88);
 cmd_box(p,438,y+48,127,24,pinned?91:94);
 for(int r=0;r<13;r++)for(int c=0;c<13;c++)if(star[r]&(1u<<c))cmd_box(p,445+c,y+53+r,1,1,ink);
 char text[48];FMT(text,"%d %s  No.%d",6+i,pinned?"해제":"관심",id);
 cmd_text(p,466,y+54,text,16,ink);
}
static void roster_draw(CmdPanel *p,RosterView *v,u32 head){
 int stars=0;
 int height=61;
 for(int i=0;i<v->count;i++)height+=roster_size(v,i);
 cmd_box(p,0,0,584,height,99);cmd_box(p,2,2,580,height-4,93);
 cmd_box(p,3,3,578,27,91);cmd_box(p,4,29,576,1,244);
 cmd_sprite(p,12,6,PIC_PERSON);cmd_text(p,40,11,v->title,54,209);
 cmd_text(p,452,11,"번호 선택  Esc 닫기",20,80);
 u32 node=V(head);int y=34;
 for(int i=0;i<v->count&&node&&node!=head;i++,node=V(node)){
   u32 button=V(node+8);if(!button)return;
   int hot=V(button+0x40)||V(button+0x3c);
   int h=roster_size(v,i);u32 obj=v->actors[i];
   const char *label=(const char *)V(button+0x34);
   cmd_box(p,10,y,564,h-2,hot?210:91);
   cmd_box(p,12,y+1,561,h-4,hot?89:i&1?92:94);
   cmd_box(p,10,y,3,h-2,hot?209:244);
   char num[2]={(char)('1'+i),0};cmd_text(p,20,y+h/2-7,num,1,209);
   u32 a=obj&&v->army==1?V(obj+0x34):obj;
   if(!a){
     cmd_sprite(p,39,y+(h-20)/2,cmd_icon(GENERIC,0,label));
     cmd_text(p,68,y+h/2-7,label,81,hot?209:208);
   }else{
     roster_face(p,35,y+2,a);
     u32 job=V(a+0x38),lv=V(a+0x48),hp=V(a+0x54),cap=V(a+0x58);
     char line[148],name[33];memcpy(name,(const void *)(a+0x18),32);name[32]=0;
     if(v->army==2)FMT(line,"%s / 병과 기본 능력",job<=14?legacy_jobs[job]:"병사");
     else FMT(line,"%s  Lv%d  %s%s",name,lv,job<=14?legacy_jobs[job]:"",(V(a+0x80)&0x40000000u)?" / 전승":"");
     cmd_text(p,115,y+8,line,44,209);
     if(!hp&&v->army==2)hp=cap;
     FMT(line,"HP %d/%d  방어 %d  명중 %d",hp,cap,V(a+0x5c),V(a+0x60));
     cmd_text(p,115,y+25,line,42,208);
     cmd_box(p,115,y+41,249,4,95);
     if(cap&&cap<=1000000)cmd_box(p,115,y+41,(hp>=cap?249:249*hp/cap),4,80);
     roster_abilities(p,390,y+8,a,0x7c);roster_abilities(p,390,y+27,a,0x80);
     u32 id=i<4?favorite_id(obj,v->army):0;
     cmd_text(p,115,y+54,label,id?52:74,hot?209:80);
     if(id){
       stars=1;
       roster_star(p,y,i,id,favorite(v->save,id),hot);
     }
   }
   y+=h;
 }
 cmd_text(p,15,y+6,stars?"별 클릭 또는 6~9 관심 전환  /  No. 인물 번호  /  1~5 선택":"초상과 능력을 비교한 뒤 원하는 줄을 클릭하세요.",84,80);
}
