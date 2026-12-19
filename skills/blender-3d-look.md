# Blender 3D house look (Kolya liked Ep179, D80) — reuse for every reel
Reference build: concepts/tower3d.py (+ tower3d_compose.py for text/sound).
- Install: `pip install --break-system-packages bpy` (Blender 5.3.1, headless). 2 CPUs here: ~5 s/frame at 432x768, 8 samples, denoise.
- Scene: Cycles CPU, view look 'AgX - Punchy', exposure -0.6, max_bounces 4; world = Nishita sky (sun elev 25°) strength .35; SUN light energy 3.5, angle 3° (crisp shadows); grey concrete ground plane 80 m (rough .85).
- Materials: Principled BSDF; bricks 4 red-orange variants rough .7 + BEVEL modifier .015; steel = black metallic rough .22; yellow crane/accents.
- Rigid body: substeps 20, iterations 30; bricks start deactivated (stable stacks). ALWAYS transform_apply(location=False, rotation=False, scale=True) — plain transform_apply(scale=True) moved origins to 0 and broke the physics once.
- Read positions via obj.evaluated_get(depsgraph).matrix_world after frame_set.
- Camera: low 3/4 (z≈1 m), lens 28, TRACK_TO an empty; keyframe camera + target so it pushes in / follows the action.
- Compose: PIL text (Poppins-Bold, black stroke), upscale LANCZOS to 1080x1920, synth sound in numpy (boom/clatter/whoosh at sim event times), volume to ≈ -15 LUFS + alimiter.
- Rules (D80): NO replays; action every ~1.5 s from frame 0; result not known by 3 s.
