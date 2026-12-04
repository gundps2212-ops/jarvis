"""Lightweight perspective-projected 3D hologram rendered on Tk Canvas."""
import math

def draw_hud(canvas, angle, state):
    canvas.delete("all")
    w,h=max(300,canvas.winfo_width()),max(250,canvas.winfo_height())
    cx,cy=w/2,h/2
    scale=min(w,h)*0.35
    a=math.radians(angle)
    color={"LISTENING":"#54f4ff","SPEAKING":"#9beaff","PROCESSING":"#ffc46b","PAUSED":"#6b8194"}.get(state,"#3498b9")
    for i in range(0,w,32):
        canvas.create_line(i,0,i,h,fill="#0b1d2b")
    for i in range(0,h,32):
        canvas.create_line(0,i,w,i,fill="#0b1d2b")
    for i in range(3):
        r=scale*(1.1+i*.11)
        canvas.create_oval(cx-r,cy-r,cx+r,cy+r,outline="#143f50")
    def project(x,y,z):
        x,z=x*math.cos(a)-z*math.sin(a),x*math.sin(a)+z*math.cos(a)
        b=.35
        y,z=y*math.cos(b)-z*math.sin(b),y*math.sin(b)+z*math.cos(b)
        d=3.7/(3.7-z)
        return cx+x*scale*d,cy+y*scale*d,z
    def curve(points,shade,width=1):
        points=[project(*p) for p in points]
        for v,q in zip(points,points[1:]):
            canvas.create_line(v[0],v[1],q[0],q[1],fill=shade if (v[2]+q[2])/2>-.18 else "#17384b",width=width)
    for j in range(-3,4):
        lat=j*math.pi/8
        curve([(math.cos(lat)*math.cos(t*math.pi/24), math.sin(lat),math.cos(lat)*math.sin(t*math.pi/24)) for t in range(49)],"#247b94")
    for j in range(8):
        lon=j*math.pi/8
        curve([(math.sin(t*math.pi/24)*math.cos(lon),math.cos(t*math.pi/24),math.sin(t*math.pi/24)*math.sin(lon)) for t in range(49)],"#247b94")
    for ring in range(3):
        tilt=.9+ring*.6
        for start in (0,16,32):
            curve([(1.24*math.cos(t*math.pi/24),1.24*math.sin(t*math.pi/24)*math.cos(tilt),1.24*math.sin(t*math.pi/24)*math.sin(tilt)) for t in range(start,start+12)],color,2)
    for i in range(20):
        t=i*2.39996+a*.2
        r=scale*(1.25+.12*math.sin(i+a))
        x,y=cx+r*math.cos(t),cy+r*math.sin(t)
        canvas.create_oval(x-1.4,y-1.4,x+1.4,y+1.4,fill=color,outline="")
    canvas.create_text(cx,cy,text="J A R V I S",font=("Segoe UI",22,"bold"),fill="#ddfaff")
    canvas.create_text(16,15,anchor="nw",text="NEURAL CORE  /  LIVE",font=("Consolas",9),fill="#69a7be")
    canvas.create_text(w-16,h-15,anchor="se",text=state,font=("Consolas",10,"bold"),fill=color)
