uniform sampler2D reflection;
in vec2 uv;
out vec4 ink;
vec3 sky(vec3 d){
    vec2 p=slope(d);
    float y=max(.0,d.y);
    float sun=length(p-slope(sunset()));
    vec4 air=texture(weather,p*vec2(.129,.55)+vec2(.04,-.2)+time*.0009);
    vec3 fog=texture(weather,p*vec2(.21,1.02)+.82+air.bb*.027).rgb;
    vec3 wisp=texture(weather,p*vec2(.51,2.22)+air.bg*.021-time*.0002).rgb;
    float plume=smoothstep(.60,1.04,.41*air.b+.36*air.g+.26*fog.r+.17*fog.g+.29*wisp.g+.136*wisp.b);
    vec3 base=mix(vec3(.045,.037,.146),vec3(.99,.201,.105),peak(y,.187));
    base+=vec3(.77,.213,.141)*peak(sun,.293);
    base+=mix(vec3(.191,.153,.437),vec3(1.,.392,.127),peak(sun,.137))*
          plume*peak(y-.23,.22)*(.71+.74*wisp.b);
    base=mix(base,vec3(.064,.046,.169),smoothstep(.306,.664,y)*fog.r);
    base+=vec3(.96,.75,.32)*(peak(sun,.062)*1.84+peak(sun,.016)*2.1);
    base+=vec3(1.,.78,.44)*peak(p.y-slope(sunset()).y,.0038)*peak(p.x-slope(sunset()).x,.31);
    return base;
}
vec3 lake(vec2 p,vec3 ray){
    vec2 t=time*vec2(.0022,-.0031);
    vec4 qa=texture(weather,vec2(p.x*1.52,p.y*3.31)+t);
    vec4 qb=texture(weather,p*vec2(4.14,9.82)+qa.rg*.072-t*.71);
    vec2 n=(qa.rb-.48)*.64+(qb.ga-.48)*.49;
    vec2 gl=vec2(uv.x,1.-uv.y);
    vec2 spread=vec2(.022,.194)*smoothstep(.0,.32,-ray.y)+vec2(.003,.02);
    vec3 tint=texture(reflection,clamp(gl+n*spread,.002,.998)).rgb;
    float glint=peak(ray.x/ray.z-slope(sunset()).x,.08+.14*abs(ray.y))*peak(ray.y+sunset().y,.32);
    float sparkle=pow(sat((qa.r*.6+qb.b*.41)*1.24),6.);
    tint*=.59+.29*qa.b;
    tint+=vec3(.01,.026,.067)*(.62+qa.b);
    tint+=vec3(1.,.46,.136)*glint*(.16+1.98*sparkle);
    vec2 w=p-boat.xz;
    float width=.0167*pow(max(0.,1.-pow(abs(w.y/.127),1.29)),.68);
    float border=abs(w.x)-width;
    float edge=(1.-smoothstep(.07,.14,abs(w.y)))*peak(border,.0042);
    float wake=abs(w.x)-.24*(.124-w.y);
    float foam=(edge*1.83+peak(wake+.005*(qa.b-.49),.0053)*1.031)*(1.-smoothstep(.048,.121,w.y));
    foam*=smoothstep(-.19,.015,w.y);
    tint+=vec3(.63,.75,.83)*foam*(.1+.93*qb.b);
    return tint;
}
vec3 bathymetry(vec2 p){
    vec2 point=atlas(p);
    float depth=max(.0,-texture(elevation,point).r);
    float bank=peak(depth,.049);
    vec4 n=texture(weather,p*.178+time*.0003);
    vec3 base=mix(vec3(.003,.028,.054),vec3(.028,.35,.485),bank);
    base+=vec3(.09,.184,.302)*(n.r*n.g+.1*n.a);
    base+=vec3(.215,.553,.684)*peak(depth,.011);
    float shelf=abs(fract(depth/.027+.5)-.5);
    base+=vec3(.137,.337,.421)*peak(shelf,.08)*bank;
    float sweep=beam(p);
    base+=vec3(1.,.337,.072)*sweep*1.53;
    return base+crossing(p);
}
void main(){
    vec2 px=(uv-.5)*vec2(1920.,-1080.);
    vec3 ray=normalize(look*fl+px.x*right+px.y*up);
    vec3 view;
    if(mirror<.0||ray.y>=-.0001){
        view=sky(ray*vec3(1.,mirror,1.));
    }else{
        vec2 p=eye.xz-ray.xz*eye.y/ray.y;
        view=chart>.999 ? bathymetry(p) : mix(lake(p,ray),bathymetry(p),chart);
        view=paint(view,p);
    }
    ink=vec4(view,1.);
}
