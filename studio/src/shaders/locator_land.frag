in vec3 local;
in vec2 coords;
out vec4 ink;
float contour(float h,float width){
    float size=max(.002,fwidth(h));
    float v=abs(fract(h+.5)-.5);
    return (1.-smoothstep(.0,width*size,v))*(1.-smoothstep(.35,1.1,size));
}
void main(){
    if(local.y<.0)discard;
    vec4 data=texture(relief,coords);
    float h=texture(elevation,coords).x;
    vec3 ray=local-eye;
    float z=length(ray);
    float high=smoothstep(.15,.83,h+.073*data.w);
    float ice=smoothstep(.49,.87,data.x+.29*data.a)*high;
    vec3 basal=mix(vec3(.016,.043,.071),vec3(.281,.409,.48),high*.21+.69*data.x);
    vec3 plate=mix(basal,vec3(.88,.9,.893),ice);
    plate+=mix(vec3(.082,.154,.193),vec3(.93,.975,1.),high*.74+data.r*.22)*data.r*.88;
    plate*=.24+.54*data.g;
    plate+=vec3(.023,.037,.046)*data.a;
    plate+=vec3(.112,.206,.252)*contour(h/.038,1.26);
    plate+=vec3(.277,.313,.318)*contour(h/.19,1.7);
    plate+=vec3(.33,.6,.74)*peak(h,.011);
    vec3 glow=vec3(1.,.276,.065);
    float ping=beam(local.xz);
    plate+=glow*ping*1.63;
    // The lake is still in the last light of day when the camera drops through.
    vec3 sky=sunset();
    float toward=dot(normalize(ray),sky);
    float height=local.y/max(.5,z);
    float wet=texture(weather,local.xz*.78+vec2(.13,h*.31)).b;
    float rock=texture(weather,local.xz*.26+local.y*.19).g;
    vec3 cliff=mix(vec3(.009,.025,.049),vec3(.16,.27,.39),data.b*data.g);
    float snow=smoothstep(.125,.293,height+.096*data.a)*(.14+.86*data.g);
    cliff+=vec3(.47,.48,.56)*snow*(.18+.82*data.b);
    cliff+=vec3(.49,.177,.065)*data.b*pow(max(0.,toward),5.)*(.08+snow*.86);
    cliff*=.451+.46*wet+.68*rock;
    float haze=smoothstep(1.0,8.2,z);
    float warmth=pow(max(0.,toward),12.);
    vec3 mist=mix(vec3(.159,.113,.253),vec3(1.,.381,.211),warmth);
    cliff=mix(cliff,mist,haze*.7);
    cliff+=vec3(1.,.319,.072)*pow(max(0.,toward),96.)*(.115+.42*haze);
    float lamps=fract(78.231*sin(dot(floor(local.xz*vec2(184.,125.)),vec2(74.888,32.4))));
    float road=peak(h-.013,.012)*smoothstep(.974,.998,lamps)*smoothstep(1.,3.,z);
    cliff+=vec3(1.,.478,.163)*road*1.33;
    vec3 map=mix(cliff,plate+crossing(local.xz),chart)+glow*ping*(1.-chart);
    ink=vec4(time>4.7?paint(map,local.xz):map,1.);
}
