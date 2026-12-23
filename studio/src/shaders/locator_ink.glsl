// The lake itself carries the typography. Disturb the ink with the surface
// normal and let the survey pulse expose the second line from the center out.
uniform sampler2D letters;
vec3 paint(vec3 base, vec2 p){
    if(time<.4 || time>32.2 || mirror<.0)return base;
    vec2 delta=p-boat.xz;
    float age=time-17.45;
    float front=.231*pow(max(0.,age),1.32);
    float gap=front-length(delta);
    float incoming=peak(gap,.14);
    vec4 n=texture(weather,p*vec2(.237,.36)+time*.0017);
    vec3 tide=texture(weather,p*vec2(.68,1.3)+n.gr*.041-vec2(.004,.003)*time).rgb;
    vec2 flow=(n.ba-.46)*.0033+(tide.gb-.46)*.0019;
    vec2 q;
    float panel;
    float reveal;
    float hot=0.;
    float dissolve=0.;
    if(time<4.7){
        // An anamorphic xAI mark appears inside the moving copper reflection.
        vec3 rel=vec3(p.x,0.,p.y)-eye;
        vec2 face=vec2(dot(rel,right),-dot(rel,up))*fl/max(.01,dot(rel,look));
        face.y-=191.*(1.-smoothstep(.0,3.8,time));
        float w=1170.+276.*smoothstep(.0,4.,time);
        q=face/w;
        q.y+=flow.y*(8.-7.*smoothstep(.0,4.,time));
        panel=0.;
        hot=.42;
        reveal=smoothstep(.43,1.75,time);
    }else if(time<17.75){
        // Georeference the baseline to the reservoir, then let the name
        // contract into the one location that the scanner selected.
        float pull=smoothstep(15.23,18.14,time);
        float open=smoothstep(4.16,6.12,time);
        vec2 local=p-mix(vec2(-.085,1.103),boat.xz,pull);
        vec2 axis=normalize(vec2(.048,-1.));
        q=vec2(dot(local,axis),dot(local,vec2(axis.y,-axis.x)));
        q/=vec2(4.99*(1.-.81*pull),5.24*(1.-.903*pull));
        q/=vec2(.68+.32*open,.44+.56*open);
        float delay=smoothstep(1.0,2.4,length(local));
        q.y+=.018*delay*(1.-open)+.013*sin(9.*local.y)*pull;
        hot=peak(time-5.,.66)+.85*pull;
        dissolve=pull*(.11+.13*pull);
        reveal=smoothstep(4.51,5.24,time)*(1.-smoothstep(16.68,17.92,time));
        panel=1.;
    }else{
        // The baseline rides the near side of the wave. The boat turns
        // across it and breaks through the lettering as we dive into the seat.
        float dive=smoothstep(28.,32.34,time);
        float bank=.18+.49*smoothstep(27.,29.,time)-.47*smoothstep(29.,31.,time);
        vec2 axis=normalize(mix(vec2(-.034,-1.),normalize(right.xz),bank));
        q=vec2(dot(delta,axis),dot(delta,vec2(axis.y,-axis.x)));
        q.y-=(.153+.101*smoothstep(23.5,29.,time))*max(.91,eye.y)*(1.-.988*smoothstep(29.08,31.54,time));
        float width=1.008*pow(max(.89,eye.y),.814);
        q/=vec2(width,width*1.07);
        q.y+=.026*(q.x*q.x*4.-.3)*(1.-dive)-.0083*incoming;
        float lift=smoothstep(17.75,19.56,time);
        q.y/=.55+.45*lift;
        hot=incoming*.85+.71*(1.-lift);
        dissolve=dive*dive*.70;
        reveal=smoothstep(17.95,19.28,time-.64*abs(q.x)+.225*incoming)*(1.-smoothstep(30.22,32.15,time));
        panel=2.;
    }
    q+=flow*(1.+dissolve*22.);
    if(abs(q.x)>.5||abs(q.y)>.124||reveal<.001)return base;
    vec2 page=vec2(q.x+.5,(.5+q.y*4.+panel)/3.);
    vec3 mask=texture(letters,page).rgb;
    float shade=texture(letters,page-vec2(.0016,.007)).g;
    float rippled=.879+.181*n.g+.136*(tide.r-.53);
    vec3 white=mix(vec3(.847,.952,1.),vec3(1.,.693,.393),sat(hot));
    vec3 tint=mix(vec3(.11,.618,.90),vec3(1.,.174,.051),sat(hot));
    vec3 outColor=base*(1.-.91*shade)*(1.-.56*mask.b);
    outColor+=tint*(mask.b*.62+mask.g*.185);
    outColor=mix(outColor,white*rippled*(1.105+.185*hot),mask.r);
    return mix(base,outColor,sat(reveal));
}
