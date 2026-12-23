#version 330
uniform float cold;
uniform float spring;
uniform float dusk;
uniform float f;
in vec2 leaf;
flat in vec3 tree;
out vec4 ink;
void main(){
    float x=abs(leaf.x);
    float y=leaf.y;
    float phase=tree.x*17.+(leaf.x>.0?.28:.0);
    float bows=(y-.05*x)*(7.3+4.*tree.x)+phase;
    float needle=sin(phase*17.+y*273.+x*14.)*sin(y*147.+x*31.);
    float whorl=fract(bows);
    float bough=(.94-.34*whorl+.104*needle)*pow(max(.0,1.-y),.81);
    if((x>bough || y<.089) && x>.013) discard;
    float day=max(cold,spring)*(1.-dusk);
    float frost=cold*(1.-spring)*smoothstep(.15,.83,whorl+.44*y+.23*needle);
    float light=(.56+.31*tree.x+.25*leaf.x)*(.74+.29*y+.13*needle);
    vec3 needles=mix(vec3(.092,.043,.049),vec3(.071,.192,.251),cold);
    needles=mix(needles,vec3(.064,.39,.148),spring);
    needles=mix(needles,vec3(.045,.018,.036),dusk);
    vec3 snow=vec3(.69,.85,.96)*(.67+.39*tree.x);
    vec3 plant=mix(needles,snow,frost)*light;
    float far=smoothstep(.93,6.3,tree.y);
    vec3 haze=mix(vec3(.39,.11,.14),vec3(.53,.69,.79),day);
    plant=mix(plant,haze,far*.56);
    float tip=whorl*y;
    float leafing=spring*(1.-dusk);
    plant+=vec3(.68,.35,.12)*tip*tree.x*(.27+.11*spring);
    plant+=vec3(.231,.304,.066)*leafing*y*tree.x*light;
    float lowHaze=smoothstep(2.4,5.1,tree.y);
    plant=mix(plant,vec3(.38,.109,.066),lowHaze*dusk*.87);
    ink=vec4(plant,.075+.62*gl_FragCoord.w);
}
