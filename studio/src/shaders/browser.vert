#version 330
in vec3 position;
in vec3 uvw;
in vec3 normal;
in vec3 shade;
in vec2 extent;
out vec3 uv;
out vec3 n;
out vec3 light;
out vec2 size;
out vec3 view;
uniform float lens;
uniform float distanceZ;
uniform vec2 anchor;

void main(){
    float d = distanceZ - position.z;
    vec2 p = position.xy-anchor;
    gl_Position=vec4((p/vec2(960.,-540.))*lens,d-7.,d);
    uv=uvw;
    n=normal;
    light=shade;
    size=extent;
    view=vec3(-p,d);
}
