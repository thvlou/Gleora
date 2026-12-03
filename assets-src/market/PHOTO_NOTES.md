# PHOTO kit (`props_photo`)

Rebuild: `"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_photo.py -- render=all|heroes|none [pose=22]`
(about 12 s to export without renders, about 4 min with every preview; `pose=N` also renders a few heroes at clip frame N to check the animations).

- **Output:** `src/assets/market/props_photo.glb` (5.5 MB) and `.json`, `assets-src/market/blend/props_photo.blend`, `previews/props_photo*.png`.
- **Units and axes:** metres at real scale, 30 fps clips. Each root `PHOTO.<variant>` has its origin at the bottom centre of its bounding box, and the front faces web +Z.
- **No brands anywhere:** text on objects is only numbers, `ISO 400`, `1:2.8`, `f=50mm` and similar.
- **Static meshes:** merged per material under each owner node (the root or a part empty) to keep draw calls low.
- **Textures:**
  - Generated with numpy.
  - Roughness (G) and metal (B) are packed in one JPEG, so the exporter passes it through instead of repacking it as PNG.
  - Normal maps are JPEG.
  - Shared materials (chrome, black paint, leatherette, brass, …) are reused by every variant.
- **Clip structure:** every clip returns to the rest pose, except toggles, which are closed at t=0 and open at the end. The manifest `clips` entries carry `trigger` and a Korean `label`.

## Variants (size = web [w, h, d] m, tris after merge)

| variant | role | size | tris | parts → clips (motion range, rest) |
|---|---|---|---|---|
| rangefinder | hero | .163 × .091 × .067 | 11.7k | `shutter_button` → `:shutter` click "셔터": z −1.4 mm and back (1 s). `advance_lever` (pivot on the spindle, Z axis) → `:advance` click "필름 감기 레버": 0 → 138° → 0, rest folded along the back. `focus_ring` (lens axis) + `lens_front` → `:focus` click "초점링": ring 0 → 70° → 0, and the front group moves out 2.4 mm. `lens` is a static group (separable lens). |
| slr | hero | .171 × .105 × .095 | 11.6k | `shutter_button` + `mirror` → `:shutter` click "미러·셔터": button −1.4 mm, mirror −44° (hidden inside the body). `rewind_crank` (spins on Z) + `rewind_crank_arm` (hinge on Y) → `:rewind` click "되감기 크랭크": arm lifts 30°, two turns, folds back (1.8 s). `advance_lever` is static. |
| twin_lens | hero | .124 × .132 × .100 | 8.2k | `hood_lid` (back hinge, X) −105°, `hood_left`/`hood_right` (side hinges, Y) ∓90°, `hood_front` (front hinge, X) +90° → `:hood` toggle "파인더 후드". Closed at t=0, open at 1 s. A ground glass with a grid sits under the hood. |
| field_camera | hero | .192 × .196 × .241 | 8.6k | `front_standard` slides −30 mm along the rails, `bellows` (pivot on the rear frame) scales Y 1 → 1.23, and `focus_knob` turns −200° → `:focus` click "벨로즈 초점" (1.33 s). |
| instant_camera | hero | .146 × .119 × .144 | 4.3k | `shutter_button` pushes in 2.2 mm. `print` (hidden inside the body at rest) slides out 74 mm from the front slot, holds, then retracts → `:eject` click "사진 배출" (1.8 s). |
| light_meter | hero | .079 × .113 × .032 | 3.4k | `needle` (pivot below the dial, Y axis; rest −32°) swings +78°, overshoots and settles at +66°, then returns → `:needle` click "바늘" (1.8 s). |
| box_camera | hero | .099 × .116 × .125 | 3.2k | `shutter_lever` (X) +40° / −8° → `:shutter` click "셔터 레버". `wind_knob` (X) turns 360° → `:wind` click "필름 감기". |
| lens_standard | item | .052 × .048 × .052 | 6.1k | Stands on its rear cap with the front up. `focus_ring` (Z) 0 → 80° → 0 → `:focus` click "초점링". |
| lens_tele | item | .081 × .086 × .177 | 6.9k | Lies on a tripod-collar foot. Has a built-in hood. No clip. |
| film_canister | item | .041 × .055 × .034 | 1.0k | Teal label with cream and orange bands, "400" and "36". Film leader sticks out of the slot. |
| film_box | item | .038 × .064 × .034 | 12 | Printed atlas box (plum and mustard): "400", "ISO 400", "36". |
| slide_mount_stack | item | .089 × .029 × .088 | 264 | 16 stacked mounts plus 2 loose ones, each with a faded-colour image, plus a rubber band. |
| contact_sheet | item | .254 × .006 × .203 | 416 | 8×10 in B/W contact print: 6 × 6 frames, rebate numbers, red grease-pencil marks. Curled corner. |
| picture_frame_gilt | item | .150 × .205 × .099 | 9.8k | Swept gilt moulding with bead rows and corner shells, sepia photo, glass, easel strut. Tilted back 12°. |
| loupe | item | .042 × .045 × .042 | 2.4k | Square base, four legs, round knurled head, clear lens. |
| film_reel_tin | item | .144 × .022 × .144 | 3.9k | `lid` (back hinge, X) −62° → `:lid` click "뚜껑" (1.4 s). A reel flange and film coil are visible inside. |
| tripod_mini | item | .194 × .232 × .170 | 2.8k | Three telescoping legs, ball head, plate. |
| flash_bulb_unit | item | .063 × .200 × .091 | 3.0k | `blade_0..7` (pivot on the bulb axis, Y) fan out to i·45° → `:fan` toggle "반사갓". Stacked upright at t=0, a full parabolic dish at 1 s. |
| photo_print_hanging | prop | .300 × .175 × .008 | 0.6k | B/W street print hung on string with two clothespins. Display: hang/wall. |
| film_strip_curl | prop | .118 × .038 × .166 | 140 | Curled colour negative strip (on its edge). |
| camera_case_leather | prop | .183 × .090 × .084 | 4.6k | Tan ever-ready case with stitching, snap, rings and strap stubs. |

## Known gaps
- All heroes stay well under 40k tris; the box camera and light meter (about 3k) are the simplest.
- Brassing and chrome wear come from noise in world-scale box UVs, not from baked edge curvature. Wear is spread across faces rather than concentrated on edges.
- The SLR mirror moves inside the closed body, so the `:shutter` clip is mostly visible through the button.
- Large printed digits use a 5×7 bitmap font, so they read as stencil/pixel lettering.
