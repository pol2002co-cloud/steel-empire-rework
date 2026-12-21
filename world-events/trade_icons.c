/* Draw the same indexed pixel artwork in the shelf and detail panel. */
#include "trade_icons.h"
static void trade_icon(CmdPanel *p,int x,int y,int good,int scale){
    if(good<0||good>=GOODS||scale<1||scale>2)return;
    int side=scale==1?20:32;
    const unsigned char *icon=scale==1?trade_pixels_20[good]:trade_pixels_32[good];
    x+=p->x+(20*scale-side)/2;
    y+=p->y+(20*scale-side)/2;
    for(int j=0;j<side;j++){
        if(y+j<p->t||y+j>=p->b)continue;
        for(int k=0;k<side;k++){
            int color=icon[j*side+k];
            if(color&&x+k>=p->l&&x+k<p->r)p->bits[(y+j)*p->pitch+x+k]=color;
        }
    }
}
