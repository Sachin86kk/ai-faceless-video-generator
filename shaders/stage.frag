#version 330
in vec3 local;
in vec3 normal;
in vec3 world;
in vec3 tint;
in vec3 shadowPos;
flat in int material;
uniform vec4 lips;
uniform vec3 eye;
uniform vec2 gaze;
uniform float pulse;
uniform float night;
uniform int speaker;
uniform bool backdrop;
uniform sampler2DShadow depthMap;
out vec4 color;
float sm(float a,float b,float x){return smoothstep(a,b,x);}
float disk(vec2 p,float r,float blur){return 1.-sm(r-blur,r+blur,length(p));}
float visibility(float nl){
    if(backdrop || nl < .02) return 1.;
    float v=0.;
    float bias=.001+.0018*(1.-nl);
    for(int i=-1;i<=1;++i)for(int j=-1;j<=1;++j)
        v+=texture(depthMap,vec3(shadowPos.xy+vec2(i,j)*.00145,shadowPos.z-bias));
    return v/9.;
}
vec3 mouth(vec3 skin,vec2 p,bool bot) {
    vec4 pose=(bot==(speaker==1) && material!=8 && material!=14) ? lips : vec4(0.,.88,0.,0.);
    float jaw=pose.x, roundness=pose.z;
    float width=.274*pose.y;
    float height=.012+jaw*.116;
    float x=p.x/width;
    float y=p.y+.044*jaw-(.048-.04*roundness)*x*x;
    float bound=height*sqrt(max(0.,1.-x*x));
    vec2 radial=vec2(x,y/height);
    float d=(length(radial)-1.)*height;
    d=max(d,abs(p.x)-width);
    if(bot) return mix(skin,vec3(.25,1.,.94),1.-sm(-.005,.006,d-.012));
    vec3 base=mix(skin,vec3(.65,.198,.165),.55*(1.-sm(.0,.034,d)));
    if(material==7) base=mix(base,vec3(.77,.105,.103),.92*(1.-sm(.016,.03,d)));
    base=mix(base,vec3(.99,.54,.44),.6*(1.-sm(.0,.012,abs(y+bound+.017)))*(1.-sm(.2,.78,abs(x))));
    vec3 inside=vec3(.19,.044,.069)+vec3(.12,.03,.043)*sm(0.,.09,-y);
    float tongue=1.-sm(.002,.015,y+height*.41+.055*x*x);
    inside=mix(inside,vec3(.945,.326,.39),tongue*sm(.05,.43,jaw));
    float tooth=sm(-.005,.006,y-height+.012+pose.w*.116+.022*x*x);
    inside=mix(inside,vec3(1.,.95,.86),tooth*sm(.025,.15,jaw));
    return mix(base,inside,1.-sm(-.005,.005,d));
}
void main(){
    vec3 n=normalize(normal), v=normalize(eye-world);
    vec3 l=normalize(vec3(-.65,1.,.83));
    float nl=dot(n,l);
    float fres=1.-max(0.,dot(n,v));
    float vis=visibility(nl);
    float key=sm(-.46,1.,nl)*(.37+.63*vis);
    vec3 a=tint;
    float gloss=.056;
    if((material==1 || material==8) && local.z>0.) {
        vec2 q=vec2(abs(local.x),local.y);
        float blush=disk((q-vec2(.58,-.22))*vec2(.8,1.3),.13,.172);
        a=mix(a,vec3(.99,.28,.23),.37*blush);
        a*=1.-.16*disk((q-vec2(.37,.028))*vec2(.82,1.),.2,.125);
        for(int i=0;i<3;i++){
            a=mix(a,vec3(.61,.225,.147),.55*disk(q-vec2(.474+float(i)*.085,-.20+.042*sin(float(i)*4.)),.015,.004));
        }
        if(q.y<-.245) a=mouth(a,local.xy+vec2(0,.403),false);
    }
    if((material==7 || material==13 || material==14) && local.z>0.){
        vec2 p=vec2(local.x*.545,(local.y+.295)*.34);
        if(p.y<.128) a=mouth(a,p,false);
        a*=1.-.16*disk(vec2(abs(local.x)-.34,local.y-.32),.19,.17);
    }
    if(material==9 && local.z>0.) {
        vec2 p=vec2(abs(local.x),local.y);
        a*=1.-.44*disk(p-vec2(.415,.065),.25,.235);
        a+=vec3(.21,.042,.025)*disk(p-vec2(.65,-.191),.16,.21);
    }
    if(material==10) {
        vec2 p=local.xy;
        float floral=abs(sin(p.y*32.0)+cos(p.x*6.0));
        a=mix(a,vec3(1.,.75,.24),.71*sm(1.78,1.98,floral));
        a=mix(a,vec3(.99,.62,.18),.85*sm(.84,.89,abs(p.x)));
    }
    if(material==2){
        vec2 p=local.xy-gaze;
        float r=length(p);
        a=vec3(1.,.971,.927)*(1.-.35*sm(.45,1.,local.y));
        vec3 iris=mix(vec3(.12,.045,.028),vec3(.83,.393,.116),sm(-.32,.78,-p.y));
        iris+=vec3(.094,.04,.014)*sin(atan(p.y,p.x)*38.)*sm(.4,.65,r);
        iris*=1.-.8*sm(.60,.72,r);
        a=mix(a,iris,disk(p,.723,.018));
        a=mix(a,vec3(.045,.021,.039),disk(p,.475,.012));
        a+=vec3(1.05)*disk(p-vec2(-.226,.279),.159,.021);
        a+=vec3(.94,.78,.53)*disk(p-vec2(.212,-.331),.071,.01);
        gloss=.1;
    }
    if(material==3) gloss=.32;
    if(material==4 && local.z>0.){
        float x=abs(local.x);
        a+=vec3(.005,.064,.08)*sm(-.4,1.,local.y);
        float h=(speaker==1)?pulse:0.;
        float led=disk((vec2(x,local.y)-vec2(.422,.18))*vec2(1.,.51+h*.07),.123,.018);
        a+=vec3(.24,1.,.94)*led;
        a+=vec3(.15,.93,1.)*.28*disk((vec2(x,local.y)-vec2(.42,.18))*vec2(1.,.6),.16,.19);
        if(local.y<-.095) a=mouth(a,vec2(local.x*.77,(local.y+.33)*.78),true);
        float sheen=sm(.61,1.,local.y+.26*local.x);
        a+=vec3(.06,.087,.12)*sheen;
    }
    vec3 amb=mix(vec3(.555,.511,.587),vec3(.48,.48,.65),night)+.07*n.y;
    vec3 lightColor=amb+key*vec3(.579,.536,.431);
    vec3 col=a*lightColor;
    if(material==12) {
        col*=1.-.34*disk((local.xy-vec2(0.,.94))*vec2(1.,1.56),.506,.43);
        col+=vec3(.04,.038,.031)*sin(8.*local.x)*sin(5.*local.y);
    }
    col+=a*vec3(.144,.059,.013)*max(0.,-n.y);
    if(material==9 || material==1 || material==8)
        col*=1.-.11*sm(.36,.67,local.y);
    if(material==7 || material==3) col+=.067*pow(max(0.,dot(n,l)),3.);
    if(material==11){
        float strand=sin(28.*local.y+8.*local.x+3.*sin(6.*local.x));
        col+=vec3(.055,.03,.012)*strand*strand;
    }
    float highlight=pow(max(dot(n,normalize(v+l)),0.),mix(26.,96.,gloss));
    col+=gloss*highlight*vis*vec3(1.,.812,.662);
    float rim=pow(max(fres,0.),2.35);
    col+=rim*(.16+.8*max(0.,dot(n,normalize(vec3(.76,.46,-.5)))))*mix(vec3(1.,.847,.57),vec3(.37,.8,1.),night);
    if(material==2 || material==4) col=mix(a,col,.42);
    if(material==5) col=a;
    if(material==6) col=mix(a*lightColor*.51,vec3(.81,1.,1.),pulse)+vec3(.13,.18,.07)*max(nl,0.);
    if(backdrop) col=mix(col,mix(vec3(.92,.86,.77),vec3(.24,.24,.5),night),clamp((-world.z-4.)*.026,0.,.65));
    color=vec4(col,1.);
}
