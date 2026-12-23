#version 330
uniform sampler2DArray web;
uniform sampler2D field;
uniform sampler2D mirror;
uniform sampler2D swell;
uniform float f;
uniform float horizon;
uniform vec3 camera;
uniform float sun;
in vec3 local;
in vec3 n;
in float detail;
in vec2 uv;
in vec3 from;
in float flick;
flat in float layer;
in float turn;
in float landed;
in float catchlight;
out vec4 ink;

float sat(float v){return clamp(v,0.,1.);}
float peak(float v,float width){return exp(-abs(v)/width);}

vec3 landscape(){
    vec3 q=local-camera;
    vec3 norm=normalize(n);
    vec2 coord=vec2(960.,horizon)+1170.*q.xy/q.z*vec2(1.,-1.);
    float d=local.z;
    float v=local.y/d;
    float rim=pow(sat(1.-abs(dot(normalize(q),norm))),2.);
    float frost=smoothstep(.094,.29,v+.061*detail)*smoothstep(.2,.72,norm.y+.29*detail);
    float day=1.-smoothstep(235.,252.,f);
    float haze=smoothstep(1.3,9.3,d);
    vec3 bounce=normalize(vec3(-1.05,2.77,4.35)-local);
    float shade=max(.0,dot(norm,bounce));
    float ao=clamp(.65+.13*detail+v,.3,1.);
    float bright=pow(peak(coord.x-964.,808.),2.);
    float altitude=smoothstep(.074,.36,v+.072*detail);
    vec3 rock=mix(vec3(.019,.043,.075),vec3(.39,.54,.79),frost);
    vec3 mountain=rock*ao*(.12+shade*.55)*(.14+sun*1.26);
    mountain+=vec3(.093,.157,.29)*(.19+.63*shade)*(.14+sun*1.15)*(.16+altitude*.84);
    mountain+=day*vec3(.03,.13,.099)*(.34+.49*(1.-frost))*(.5+.55*norm.y);
    mountain+=day*vec3(.94,.80,.71)*pow(shade,3.)*(.06+.35*rim+.53*frost)*ao;
    vec3 nearMist=mix(vec3(.19,.28,.65),vec3(.94,.38,.72),haze*.62);
    vec3 farPeaks=mix(vec3(.114,.305,.43),vec3(.67,.47,.48),pow(haze,2.4));
    farPeaks*=clamp(.91+.15*shade+.09*detail+.13*rim,.56,1.21);
    farPeaks+=frost*vec3(.29,.32,.28);
    vec3 mist=mix(nearMist*1.17,farPeaks,day);
    mountain=mix(mountain,mist,(.19+sun*.64)*haze*.78);
    mountain+=day*vec3(.92,.5,.21)*haze*bright*(.51+.176*rim);
    mountain+=vec3(.33,.79,.91)*rim*day*.13*ao;
    float glint=fract(78.231*sin(dot(floor(local.xz*vec2(184.,125.)),vec2(74.888,32.4))));
    mountain+=vec3(1.,.51,.19)*peak(local.y-.013,.0084)*smoothstep(.97,.998,glint)*smoothstep(1.,3.,d)*(.8+detail*.14);
    return mountain;
}

vec3 water(){
    vec3 v=vec3(local.x,0.,local.z)-camera;
    vec2 screen=vec2(960.,horizon)+1170.*v.xy/v.z*vec2(1.,-1.);
    float h=max(screen.y-horizon,0.);
    float dep=sat(h/(1080.-horizon));
    vec2 a=texture(swell,screen/vec2(1920.,496.)+f*vec2(-.0012,.0027)).rg*4.-2.;
    vec2 bent=vec2(screen.x+(1.+dep*6.)*a.r,horizon-h*(1.15+1.12*dep)+(4.+46.*dep)*a.g);
    vec3 sky=texture(field,bent/vec2(1920.,1080.)).rgb;
    vec2 refl=vec2(bent.x,screen.y+(1.6+17.*dep)*(.42*a.r+.59*a.g));
    vec4 stone=texture(mirror,vec2(refl.x/1920.,1.-refl.y/1080.));
    vec3 light=mix(sky,stone.rgb,stone.a);
    float glitter=peak(bent.x-962.,193.)*smoothstep(.42,.93,a.r-a.g*.38);
    float day=1.-smoothstep(237.,251.,f);
    vec3 water=light*(.67-.32*dep+.051*a.g)+vec3(.005,.012,.033);
    water+=vec3(.006,.22,.21)*day*(.41+dep*.27);
    water+=day*glitter*vec3(.96,.96,.74);
    return water;
}

void main(){
    float daylight=1.-smoothstep(237.,251.,f);
    float angle=sin(turn);
    vec2 corner=(.5-abs(uv-.5))*vec2(1.,.62);
    float r=.043*(1.-landed);
    vec2 d=r-corner;
    float sdf=r-length(max(d,0.))-min(max(d.x,d.y),0.);
    if(sdf<-.00001)discard;
    vec3 color=vec3(0.);
    vec2 coord=uv;
    float hinge=smoothstep(-4.65,-2.62,flick+uv.x*.37-uv.y*.43);
    if(hinge<1.){
        // Underside of the window, at the beginning of its turn.
        vec2 st=coord;
        st.y=1.-st.y;
        vec3 face=texture(web,vec3(st,layer)).rgb;
        if(st.y>.139 && st.y<.151 && st.x<fract(.024*f+.53*layer))face=vec3(.09,.65,.56);
        float spec=pow(.5+.5*cos(turn*5.45+uv.y+uv.x*.9+from.x*.65),17.);
        color=face*(.38+.48*max(.06,angle)+.18*catchlight);
        color+=vec3(.53,.73,.88)*(.25*spec+.03*catchlight);
    }
    if(hinge>.001){
        vec3 world=local.y>0.?landscape():water();
        color=mix(color,world,hinge);
    }
    float rim=exp(-sdf*287.);
    float join=peak(flick+.76,.67)*peak(sdf,.091)*.86;
    float run=peak(flick+1.64-uv.x*.65+uv.y*.17,.25);
    float rail=peak(sdf,.004)*(1.-smoothstep(.0,3.8,flick));
    color+=vec3(.61,.95,1.)*daylight*(rim*(1.-landed)*.38+join*1.32+rail*(.53+run)*.89);
    color+=vec3(.82,.99,1.)*run*.095;
    ink=vec4(color,1.);
}
