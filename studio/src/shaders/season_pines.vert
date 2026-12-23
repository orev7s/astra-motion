#version 330
// Low spruce and fir stands root directly at the vertices of the mountains.
uniform vec3 camera;
uniform float water;
uniform float horizon;
uniform float f;
in vec2 corner;
in vec3 position;
in vec3 habit;
out vec2 leaf;
flat out vec3 tree;
void main(){
    float h=corner.y;
    float height=habit.x*smoothstep(300.,305.,f);
    float sway=sin(14.*position.x+8.*position.z+.34*f)*.012*height;
    vec3 v=position-camera;
    v.z-=.006;
    v.x+=height*corner.x*habit.y+sway*h*h;
    v.y=(position.y+h*height)*water-camera.y;
    gl_Position=vec4(1170.*v.x/960.,((540.-horizon)*v.z+1170.*v.y)/540.,v.z-.33,v.z);
    leaf=corner;
    tree=vec3(habit.z,position.z,position.y);
}
