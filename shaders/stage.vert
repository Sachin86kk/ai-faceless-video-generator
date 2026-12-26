#version 330
in vec3 vertex;
in vec3 center;
in mat3 basis;
in vec3 paint;
in vec2 params;
uniform mat4 camera;
uniform mat4 light;
out vec3 local;
out vec3 normal;
out vec3 world;
out vec3 tint;
out vec3 shadowPos;
flat out int material;
void main(){
    // Superellipsoids, with a separate exponent for each mesh instance.
    vec3 a = max(abs(vertex),vec3(0.000001));
    local = sign(vertex)*pow(a,vec3(params.x));
    world = center + basis*local;
    normal = transpose(inverse(basis))*(sign(vertex)*pow(a,vec3(2.-params.x)));
    tint = paint;
    material = int(params.y);
    shadowPos = (light*vec4(world,1)).xyz*.5+.5;
    gl_Position = camera*vec4(world,1);
}
