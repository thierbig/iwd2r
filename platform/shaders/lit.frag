#version 450

// The world under the light map (platform/lighting.h). The picture is drawn as
// smooth.frag or sharp.frag draws it, multiplied with the light in linear
// colour, and its bright ends are rolled off instead of cut.
layout(set = 2, binding = 0) uniform sampler2D frameTexture;
layout(set = 2, binding = 1) uniform sampler2D lightTexture; // red, green, blue; the air's glow
layout(set = 2, binding = 2) uniform sampler2D fromTexture; // towards the light; its share; how much bluer the night is

layout(set = 3, binding = 0) uniform Region {
    vec4 frameRect; // left, top, right, bottom in texels
    vec4 dest; // destination origin x, y in output pixels; scale x, y (output pixels per texel)
    vec4 params; // 1 for sharp.frag's way; texels per world pixel; light texels per texel
};

layout(location = 0) out vec4 color;

vec3 Picture(vec2 at)
{
    return texture(frameTexture, clamp(at, frameRect.xy + 0.5, frameRect.zw - 0.5) / vec2(textureSize(frameTexture, 0))).rgb;
}

float Bright(vec2 at)
{
    return dot(Picture(at), vec3(0.3, 0.55, 0.15));
}

// Exact: the usual short cuts turn what is nearly black into black.
vec3 Linear(vec3 c)
{
    return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

vec3 Shown(vec3 c)
{
    c = max(c, vec3(0.0));
    return mix(1.055 * pow(c, vec3(0.416666667)) - 0.055, c * 12.92, lessThan(c, vec3(0.0031308)));
}

// From the knee on everything up to most is brought under 1, without a bend.
// By the strongest channel, so that a colour stays what it is.
vec3 Shoulder(vec3 c, float most)
{
    const float knee = 0.5;
    float peak = max(c.r, max(c.g, c.b));
    float s = (max(most, 1.0) - knee) / (1.0 - knee);
    float t = clamp((peak - knee) / (max(most, 1.0) - knee), 0.0, 1.0);
    float over = knee + (1.0 - knee) * s * t / (1.0 + (s - 1.0) * t);
    return peak > knee ? c * (over / peak) : c;
}

void main()
{
    vec2 q = frameRect.xy + (gl_FragCoord.xy - dest.xy) / dest.zw;
    vec2 at = q;
    if (params.x > 0.5) {
        vec2 p = q - 0.5;
        at = floor(p) + clamp((fract(p) - 0.5) * dest.zw, -0.5, 0.5) + 1.0;
    }
    vec3 painted = Picture(at);
    vec2 lit = q * params.zw;
    vec4 light = texture(lightTexture, lit);
    vec4 from = texture(fromTexture, lit);

    // The painting's own shading stands for its shape: what gets brighter
    // towards the light faces it. Two sizes of detail.
    float a = 1.1 * params.y;
    float b = 3.2 * params.y;
    vec2 slope = vec2(Bright(q + vec2(a, 0.0)) - Bright(q - vec2(a, 0.0)), Bright(q + vec2(0.0, a)) - Bright(q - vec2(0.0, a)))
        + vec2(Bright(q + vec2(b, 0.0)) - Bright(q - vec2(b, 0.0)), Bright(q + vec2(0.0, b)) - Bright(q - vec2(0.0, b)));
    float faces = clamp(1.0 - 1.6 * from.z * dot(slope, from.xy), 0.55, 1.5);

    vec3 c = Linear(painted);
    vec3 l = light.rgb * faces;
    // The stronger a light, the whiter: a person beside a fireball keeps the
    // colours they have.
    float night = from.w * (1.0 + 0.17 * (from.w - 1.0)); // what a light is stronger by then
    float strong = max(l.r, max(l.g, l.b)) / max(night, 1.0);
    l = mix(l, vec3(dot(l, vec3(0.3, 0.55, 0.15))), 0.4 * smoothstep(1.8, 3.6, strong));
    // What is painted dark already loses little between the lights, or nothing
    // would be seen there any more.
    float kept = 0.86 * (1.0 - smoothstep(0.1, 0.5, max(painted.r, max(painted.g, painted.b))));
    l *= max(kept / max(max(l.r, max(l.g, l.b)), 0.01), 1.0);
    // What shines by itself is not lit by its own light. The fires of a spell
    // keep their colours, which are their light's; snow beside them is as bright
    // but not of that colour.
    float peak = max(painted.r, max(painted.g, painted.b));
    float most = max(l.r, max(l.g, l.b));
    float hues = dot(painted, light.rgb) / max(length(painted) * length(light.rgb), 0.001);
    float alike = smoothstep(0.8, 0.95, hues);
    l = mix(l, vec3(clamp(0.8 * most, 1.0, 1.3)), smoothstep(0.55, 0.9, peak) * smoothstep(1.5, 4.0, most) * alike);
    // A flame gets back what the night took.
    vec3 day = painted * vec3(vec2(pow(max(from.w, 1.0), 0.4545)), 1.0);
    float flame = smoothstep(0.4, 0.7, max(day.r, day.g)) * clamp(light.a * 2.5 - 0.2, 0.0, 1.0)
        * smoothstep(0.9, 0.97, dot(Linear(day), light.rgb) / max(length(Linear(day)) * length(light.rgb), 0.001));
    l = mix(l, vec3(night, night, night / max(from.w, 1.0)) * 1.1, flame);


    vec3 o = c * l;
    // The air around a flame.
    vec3 hue = light.rgb / max(max(light.r, light.g), max(light.b, 0.001));
    // Not over what the party has not seen, which is black all around.
    float c1 = 13.0 * params.y;
    float seen = smoothstep(0.02, 0.1, 0.25 * (Bright(q + vec2(c1, c1)) + Bright(q + vec2(-c1, c1)) + Bright(q + vec2(c1, -c1)) + Bright(q + vec2(-c1, -c1))));
    o += hue * hue * light.a * light.a * seen * 0.085 * (1.0 - clamp(o, 0.0, 1.0));
    o = Shown(Shoulder(o, max(l.r, max(l.g, l.b))));
    // Less than one step of a colour, so that no rings show in a soft fall.
    float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
    color = vec4(o + grain / 255.0, 1.0);
}
