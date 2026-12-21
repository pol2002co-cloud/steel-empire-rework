/* Use the native map's sub-hour clock for position. The display timer only
   animates foam and smoke and cannot move a paused ship or consume RNG. */
static int ship_advance(const Vessel *v,int distance){
    if(v->state<SL_SAIL)return 0;
    if(v->state!=SL_SAIL)return distance/2;
    u32 now_hour=V(0x48d388);
    if(now_hour<v->start)return 0;
    if(now_hour>=v->due)return distance;
    int delay=ship_delay(v),age=now_hour-v->start,leg=v->due-v->start-delay;
    int first=leg/2,base=0;
    /* Hazard checks use floor(leg/2) hours even on odd-duration voyages.
       Holding here during a delay prevents a jump back toward the origin. */
    if(age>=first){
        if(age<first+delay)return distance/2;
        age-=first+delay;leg-=first;
        if(first)base=distance/2;
    }else{
        leg=first;distance/=2;
    }
    if(leg<=0)return base;
    int length=distance-base;
    return base+(age*length+(length*road_tick()+128)/256+leg/2)/leg;
}
static int ship_progress(const Vessel *v){return ship_advance(v,1000);}
static int ship_moving(const Vessel *v){
    if(v->state!=SL_SAIL||V(0x48d388)<v->start||V(0x48d388)>=v->due)return 0;
    int delay=ship_delay(v);
    return !delay||V(0x48d388)>=v->start+(v->due-v->start-delay)/2+delay;
}

/* Screen and radar share the same world-space centers. Only the world view
   separates secondary berths. The chart represents the entire harbor. */
static int ship_pose(const Vessel *v,int slot,int *x,int *y,int *dx,int *dy){
    if(!v->type||v->type>3||v->state<SL_DOCK||v->state>SL_STORM)return 0;
    int from=port_index(v->port),to=port_index(v->dest);
    if(from<0)return 0;
    int buoy=sea_xy[from][0]+240*sea_xy[from][1];
    int berth=slot?sea_berth[from][slot-1]:buoy;
    if(v->state==SL_DOCK){
        *x=32*(berth%240)+16;*y=32*(berth/240)+16;
        *dx=1;*dy=0;return 1;
    }
    int k=sea_lane(from,to);
    if(k<0)return 0;
    int a=sea_offsets[k],last=sea_offsets[k+1]-1;
    int length=sea_nodes[last][1],approach=slot?64:0;
    int t=ship_advance(v,length+2*approach)-approach;
    int p,q,n;
    if(t<0){
        p=berth;q=buoy;n=approach;t+=approach;
    }else if(t>length){
        p=sea_xy[to][0]+240*sea_xy[to][1];q=sea_berth[to][slot-1];
        n=approach;t-=length;
    }else{
        if(from>to)t=length-t;
        while(a+1<last&&sea_nodes[a+1][1]<t)a++;
        p=sea_nodes[a][0];q=sea_nodes[a+1][0];n=sea_nodes[a+1][1]-sea_nodes[a][1];
        t-=sea_nodes[a][1];
        if(from>to){int swap=p;p=q;q=swap;t=n-t;}
    }
    /* Do not round to tiles before projecting: a tile spans 32 map pixels. */
    *x=16+32*((p%240)*(n-t)+(q%240)*t)/n;
    *y=16+32*((p/240)*(n-t)+(q/240)*t)/n;
    int u=q%240-p%240,w=q/240-p/240,ax=u<0?-u:u,ay=w<0?-w:w;
    *dx=ax*5<ay*2?0:u<0?-1:1;
    *dy=ay*5<ax*2?0:w<0?-1:1;
    return 1;
}
static int ship_position(const Vessel *v,int *x,int *y,int *dx,int *dy){
    return ship_pose(v,0,x,y,dx,dy);
}
static int ship_mini(const EXSave *s,int slot,int *x,int *y){
    int dx,dy;
    const Vessel *v=s->fleet+slot;
    if(!ship_pose(v,slot,x,y,&dx,&dy))return 0;
    return v->state>=SL_PIRATE?68:v->state==SL_DOCK?209:32;
}

/* Called before the existing land overlay. Reuse its single surface lock.
   Parent clipping is independent of the renderer's current repaint clip. */
static int ship_field(const EXSave *s,u32 parent,u32 surface){
    u32 camera=V(parent+0x38);
    int locked=0,width=V(parent+12),height=V(parent+16);
    CmdPanel p;
    u32 ticks=0;
    for(int i=0;i<3;i++){
        const Vessel *v=s->fleet+i;
        int x,y,dx,dy;
        if(!ship_pose(v,i,&x,&y,&dx,&dy))continue;
        x-=(int)V(camera+8);y-=(int)V(camera+12);
        if(x<-56||y<-40||x>=width+56||y>=height+40)continue;
        if(!locked){
            NoticeApi api;
            ticks=notice_api(&api)?api.ticks():0;
            ((u32 (TC *)(u32))0x403a70)(surface);
            locked=1;
            p=(CmdPanel){(unsigned char*)V(surface+0x50),V(surface+0x6c),
                 V(surface+0x48),V(surface+0x4c),V(surface+0x54),V(surface+0x58),
                 V(surface+0x5c)+1,V(surface+0x60)+1,surface};
            if(!p.bits||p.pitch<=0)return locked;
            if(p.l<p.x)p.l=p.x;if(p.l<0)p.l=0;
            if(p.t<p.y)p.t=p.y;if(p.t<0)p.t=0;
            if(p.r>p.x+width)p.r=p.x+width;if(p.r>p.pitch)p.r=p.pitch;
            if(p.b>p.y+height)p.b=p.y+height;
            if(p.l>=p.r||p.t>=p.b)return locked;
        }
        int phase=(ticks/105+3*i)&7;
        sailing_art(&p,x,y,v->type,dx,dy,phase,ship_moving(v));
        /* Small ship number pennant. Red flags mark encounters, amber marks
           a mooring or a temporary delay. Keep it clear of the HD hull. */
        static const unsigned char numerals[3][5]={{2,6,2,2,7},{7,1,7,4,7},{7,1,7,1,7}};
        int alert=v->state>=SL_PIRATE,ink=alert?68:ship_moving(v)?32:209;
        int left=x-4+(i-1)*11,top=y-27;
        cmd_box(&p,left,top,9,10,95);cmd_box(&p,left+1,top+1,7,1,ink);
        for(int j=0;j<5;j++)for(int k=0;k<3;k++)
            if(numerals[i][j]&(4>>k))cmd_box(&p,left+3+k,top+3+j,1,1,208);
        if(alert){
            cmd_box(&p,left+8,top,5,10,95);
            cmd_box(&p,left+9,top+1,2,5,68);cmd_box(&p,left+9,top+7,2,2,68);
        }
    }
    return locked;
}
