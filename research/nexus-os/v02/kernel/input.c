/* PS/2 controller polling; all waits bounded. Keyboard set 1, packet mouse. */
static unsigned mouse_x,mouse_y,mouse_enabled,mouse_button,mouse_byte;static uint8_t mouse_packet[3];
static int input_ready(void){for(unsigned i=0;i<50000;i++)if(!(inb(0x64)&2))return 1;return 0;}
static int ps2_cmd(uint8_t v){if(!input_ready())return 0;outb(0x64,v);return 1;}
static int ps2_data(uint8_t v){if(!input_ready())return 0;outb(0x60,v);return 1;}
static int ps2_read(uint8_t *v){for(unsigned i=0;i<50000;i++)if(inb(0x64)&1){*v=inb(0x60);return 1;}return 0;}
static int mouse_command(uint8_t v){uint8_t ack;return ps2_cmd(0xd4)&&ps2_data(v)&&ps2_read(&ack)&&ack==0xfa;}
static void input_init(void){
    mouse_x=screen.width/2;mouse_y=screen.height/2;
    for(unsigned i=0;i<32&&(inb(0x64)&1);i++)(void)inb(0x60);
    uint8_t config=0;
    if(ps2_cmd(0x20)&&ps2_read(&config)&&ps2_cmd(0x60))ps2_data((uint8_t)((config|0x40)&~0x33));
    (void)ps2_cmd(0xae);
    if(ps2_cmd(0xa8)&&mouse_command(0xf6)&&mouse_command(0xf4)){mouse_enabled=1;serial("NX02:PS2_MOUSE_READY\r\n");}
}
static void input_events(void(*key)(unsigned),void(*pointer)(unsigned,unsigned,unsigned,unsigned)){
    for(unsigned i=0;i<96;i++){
        uint8_t st=inb(0x64);if(!(st&1))break;uint8_t v=inb(0x60);
        if(st&0x20){
            if(!mouse_enabled)continue;
            if(!mouse_byte&&!(v&8))continue;
            mouse_packet[mouse_byte++]=v;if(mouse_byte==3){mouse_byte=0;uint8_t flags=mouse_packet[0];if(!(flags&0xc0)){int dx=(int)mouse_packet[1]-((flags&0x10)?256:0),dy=(int)mouse_packet[2]-((flags&0x20)?256:0);int x=(int)mouse_x+dx,y=(int)mouse_y-dy;if(x<0)x=0;if(y<0)y=0;if(x>=(int)screen.width)x=(int)screen.width-1;if(y>=(int)screen.height)y=(int)screen.height-1;mouse_x=(unsigned)x;mouse_y=(unsigned)y;}/* Even overflow packets carry button state; never strand a held drag. */if(pointer)pointer(mouse_x,mouse_y,flags&1,mouse_button);mouse_button=flags&1;}
        }else key(v);
    }
}
