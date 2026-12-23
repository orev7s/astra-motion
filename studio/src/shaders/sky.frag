#version 330
// Emissive gas in polar flow, several wavelengths sharing the same front.
uniform sampler2D weather;
uniform sampler2D night;
uniform float time;
uniform float horizon;
in vec2 uv;
out vec4 frag;
float sat(float v){return clamp(v,0.,1.);}
float peak(float v,float width){return exp(-abs(v)/width);}
float gas(vec2 p){return texture(weather,p).r;}
void main(){
    vec2 px=uv*vec2(1920.,1080.);
    float rise=smoothstep(-14.,.2,time);
    vec2 at=px-vec2(772.,274.);
    vec2 globe=uv+vec2(.0046*time,-(horizon-764.)/1100.);
    vec3 fields=texture(weather,globe*.73+.19).rgb;
    float hz=clamp(1.13-(horizon-px.y)/598.,0.,1.);
    // The last moment before the blast pulls exposure away from the landscape.
    float eclipse=1.-.81*peak(time+1.,.51);
    vec3 sky=mix(vec3(.006,.011,.036),vec3(.11,.14,.31),hz*hz);
    float lane=peak(globe.y-.27+.28*globe.x-.13*fields.r,.094);
    sky+=vec3(.18,.22,.46)*(.07+lane)*pow(fields.g,3.);
    sky+=texture(night,globe*vec2(.86,.88)).rgb*(1.-hz*.80)*.89;
    sky*=eclipse;
    float burst=max(0.,time+.31);
    float onset=smoothstep(0.,.61,burst);
    if(burst>0.){
        float ro=length(at);
        float a=atan(at.y,at.x);
        vec2 dir=at/(ro+.01);
        float radius=106.*pow(burst,.903);
        float rn=ro/radius;
        float age=smoothstep(1.,16.,burst);
        vec2 shell=at/(radius+109.);
        vec3 n=texture(weather,vec2(.35,.25)+dir*.331+shell*.341+vec2(-.011*burst,.006*burst)).rgb;
        vec3 ab=texture(weather,dir*.137+shell*.26+.51+n.br*.09).rgb;
        vec3 fil=texture(weather,shell*.81+n.rg*.07).rgb;
        float flow=.56*n.r+.25*ab.g+.24*fil.b;
        // Gas shears into radial filaments, then separates at the ion front.
        float ridged=1.-abs(n.b*2.-1.);
        float veins=texture(weather,dir*2.7+at*.00021+.9).g;
        float ray=pow(max(0.,veins*1.21-.11),4.)*.83+
                pow(texture(weather,dir*.61+.38).b,6.)*1.1;
        float diamond=pow(abs(dir.x),7.)+pow(abs(dir.y),7.);
        float edge=radius*(.75+.098*diamond+.075*sin(a*7.+.24*burst)+.21*(flow-.46));
        float e=(ro-edge)/max(1.,radius);
        float clouds=peak(e,.149)*sat(flow*1.9-.53);
        float iris=peak(e+.06+.13*fil.b,.043)*sat(2.*ab.b-.41);
        float bow=peak(ro-radius*.987,1.63+age*7.)*(.44+flow);
        float wake=peak(ro-radius*.963,26.+34.*age);
        float tint=sin(a*3.+.15*burst+flow*5.)*.46+.52;
        vec3 cool=mix(vec3(.13,.21,.97),vec3(.04,.91,1.),tint);
        vec3 hot=mix(vec3(.91,.18,.51),vec3(.35,.13,.95),tint);
        vec3 plume=mix(hot,cool,smoothstep(.15,.83,ab.g+.23*sin(a*5.+.14*burst)));
        float filled=1.-smoothstep(.72,1.16,rn);
        vec3 exhale=(clouds*(1.9+1.6*ridged)+iris+.55*filled*flow)*plume;
        exhale+=vec3(.94,.89,1.)*pow(max(0.,clouds),2.3)*1.31;
        exhale+=mix(vec3(.46,.26,1.),vec3(.54,.91,1.),tint)*(bow*.88+wake*.29);
        exhale+=vec3(.37,.45,1.)*peak(ro-radius,5.+age*15.)*.36;
        exhale+=pow(sat(1.-rn*.54),2.)*ray*mix(plume,vec3(1.,.89,.8),.37)*(2.43-2.24*age);
        // Sparkling curtains appear where the expelled gas loses momentum.
        float shimmer=texture(weather,vec2(globe.x*2.7,.34*globe.y-.008*burst)+vec2(.16,.29)).b;
        float slope=globe.x+.083*globe.y;
        vec3 curtain=vec3(0.);
        for(int k=0;k<3;k++){
            float z=float(k);
            float arc=.09+.109*z+.131*sin(slope*7.7+z*2.3+.045*burst)+.128*slope+
                      .062*sin(14.*slope-.061*burst+z)+.018*fields.g;
            float diff=globe.y-arc;
            float rayp=pow(texture(weather,vec2(slope*2.11-.003*burst,.2+globe.y*.087+z*.16)).b,2.);
            float ribbons=peak(diff,diff<0.?.116:.012)*(.43+.74*shimmer+1.62*rayp);
            vec3 tint1=k==2 ? vec3(.96,.18,.58) : (k==1 ? vec3(.076,.86,.92) : vec3(.19,.28,.96));
            curtain+=tint1*ribbons;
        }
        sky+=onset*(exhale*(.90-.53*age)+curtain*filled*smoothstep(4.,15.,burst)*.72);
        sky+=vec3(.6,.15,.23)*pow(hz,4.)*age;
        // Four-point source underneath the spreading gas. An instantaneous
        // white core decays to a white-blue remnant, without a solid disk.
        float charge=peak(burst-1.32,.68);
        float r=ro/(1.+.22*diamond);
        vec2 anam=abs(at);
        float over=peak(r,68.+172.*charge)*(1.92+1.21*flow+.16*ray);
        float blue=peak(r,212.+188.*charge)*(1.06-.73*age);
        float span=peak(anam.x,687.)*peak(anam.y,4.+9.*charge);
        float streak=peak(anam.y,222.)*peak(anam.x,4.+5.*charge);
        float core=2790./(ro*ro+115.)*(1.-.77*age);
        sky+=onset*(vec3(.59,.83,1.)*(span*(.72-.43*age)+streak*(.65-.36*age)+core)+
                vec3(.15,.26,.88)*blue+vec3(.61,.91,1.)*over*(1.-.96*age)+
                vec3(.42,.57,.97)*charge*peak(ro,801.));
    }
    frag=vec4(sky,1.);
}
