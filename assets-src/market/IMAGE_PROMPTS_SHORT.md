# Gleora 물건·소품 이미지 — 짧은 프롬프트 (2026-11-13)

자세한 판(`IMAGE_PROMPTS.md`)을 줄였다. **프롬프트 하나에 가게 줄 하나만 바꿔 넣는다.** 결과는 가게당 이미지 1장(물건 6 + 재고 10 = 16칸), 9장이면 끝난다.

## 쓰는 법

1. 아래 '공통 프롬프트'를 붙여 넣는다.
2. 맨 끝 `SHOP:` 뒤에 아래 표에서 그 가게 줄 하나를 붙인다.
3. 그 가게 화면 `Gleora/docs/archive/captures/2026-11-12/stage2/after-<가게>-c.jpg` 를 첨부한다. 없어도 되지만 있으면 색·마모가 맞는다.
4. 저장: `design/asset-refs/<가게>.png`. 마음에 드는 칸 번호만 적어 두면 된다 (왼쪽 위부터 1~16).

## 공통 프롬프트

```
Reference sheet for 3D-modelling props in "Gleora", a realistic first-person game set inside a cramped second-hand shop in a 1980s–90s Seoul market alley. Match the palette and wear of the attached screenshot; do not copy its objects.
Photoreal studio shot, 4×4 grid on a plain warm light-grey background, one subject per cell, fully visible with space around it, true relative scale, soft even daylight, slightly high three-quarter front view, used and lightly worn.
Cells 1–6: single detailed items a visitor would pick up and inspect, each with a clearly different silhouette and a visible moving part.
Cells 7–16: bulk shelf stock shown as groups — stacks, rows, tied bundles, jars in a row, open bins of small parts, leaning sheets, hanging bags. At most 3 box-shaped groups. Vary colours within the palette.
No text, letters, logos or brand marks anywhere (labels blank or plain numbers only). Generic designs that do not resemble any real product. No people.
SHOP:
```

## 가게 줄 (하나만 골라 `SHOP:` 뒤에)

```
PHOTO — photo studio & used-camera shop; walnut, brass, black leatherette, chrome, faded film-box colours. Items: folding bellows camera, slide projector, film developing tank with reel, darkroom timer, stereo slide viewer, small enlarger. Stock: stacked darkroom trays, amber chemical bottles, open box of film canisters, black photo-paper envelopes, soft camera bags, basket of lens caps, pastel slide boxes, upright albums, tied tripod legs, folded round reflectors.
```
```
CODE — cramped electronics market stall; beige plastics, PCB green, black, colourful wire, white/orange cardboard. Items: portable B&W CRT TV, handheld radio transceiver, chunky desk calculator, analogue multimeter, portable cassette player, small wooden tube radio. Stock: bundled IC tubes, reels of taped resistors, hanging bags of transistors, basket of remote controls, pile of heat sinks, nested speaker cones, PCB rack, tray of keycaps, box of small motors, jars of screws.
```
```
WEB — 1990s computer shop; putty beige, light grey, translucent blue/green plastics, navy binders. Items: pair of beige PC speakers, flatbed scanner, external box modem with lights, trackball, game pad, 5.25-inch external drive. Stock: upright colourful software boxes (abstract graphics), tower of CD jewel cases, ribbon-cartridge boxes, expansion cards in silver bags, pile of mouse pads, hanging grey cables, tray of memory modules, fanned coloured floppies, crate of beige mice, rolled printer cables.
```
```
UI — Euljiro meter & switch parts shop; hammertone grey-green, black bakelite, cream enamel, signal red/amber/green, brass. Items: red emergency-stop button box, twin VU meters, seven-segment display board, cam timer dial, rotary selector switch, strip of three lit push buttons. Stock: hanging bags of connectors, bundled terminal strips, row of clear relay boxes, tray of lamp sockets, bundles of cable ties, rolls of heat-shrink, pile of small transformers, jars of button caps, coils of battery cable, toggle switches in foam.
```
```
GRAPHIC — Euljiro print shop & art-supply store; paper white, kraft, riso inks (fluoro pink, blue, yellow, green), black. Items: long-reach stapler, bone folders on leather pad, comb-binding machine, heavy paper punch, poster carrying tube, box of embossed paper samples. Stock: coloured paper bundles in a wire rack, envelope boxes, tower of masking tape, row of ink bottles, leaning chipboard, tin of coloured pencils, tied rolled prints, tray of erasers, hanging clipboards, stacked sketchbooks.
```
```
TYPE — letterpress & type workshop; dark walnut, brass, lead grey, black ink, cream paper, oxblood. Type faces show only single mirrored letters, numbers or ornaments. Items: heavy office typewriter, type-casting hand mould, brass composing stick with type, ink slab with knife, table proof roller, framed wood-type ornaments. Stock: upright bundles of wooden spacers, row of ink tins, basket of twine spools, clipped proof sheets on a nail, paper-wrapped type packets, loose blotting paper, tray of brass rules, rolled cream paper, jar of quoins, folded ink rags.
```
```
MOTION — projection booth & film shop; gunmetal, black crinkle paint, aluminium, film-can silver and teal, VHS black, red accents. Items: hand-crank 16 mm camera, director's viewfinder, film rewinders on a bench, small fresnel spotlight, boom microphone, projector lamp in padded box. Stock: basket of film cores, splicing tape rolls on a spindle, projector bulb boxes, video tapes in plain sleeves, pile of tripod heads, bowl of lens caps, cable drums, film cans on edge in a rack, leaning colour gel sheets, reels hanging on pegboard.
```
```
COLOR — paint & pigment shop; saturated primaries, violet, orange, green, galvanised metal, glass, white. Items: paint-mixing scale, canvas brush roll, roller in a paint tray, palette knives on a palette, glass mortar with pigment, rack of six tinting tubes. Stock: row of spray cans, bundled roller covers, standing pigment sacks, bundles of stir sticks, paint tubes upright in a box, tray of empty jars, stacked palettes, new brushes in a cup, colour-card rack, long row of tester pots.
```
```
ICON — sign & signage workshop; enamel red, blue, yellow, white, galvanised steel, rust. Signs show only pictograms, arrows, numbers or shapes. Items: bent neon-tube arrow sample, small pictogram light box, wrought-iron sign bracket, roadside reflectors on stalks, embossed door-number plates, tin arrow stencil with brush. Stock: leaning coloured acrylic sheets, rolls of reflective sheeting, rivet boxes, tied steel brackets, coil of chain, stack of blank enamel plates, lettering brushes in a jar, S-hooks on a rail, leaning corrugated offcuts, tray of stencil tiles.
```

## (선택) 한 장으로 9곳 분위기만 먼저 보기

모델링용으로는 작지만, 9곳 물건이 서로 다른지 한 번에 확인할 때 쓴다.

```
One image, 3×3 grid of shelf still-lifes for "Gleora", a realistic game set in second-hand shops in a 1980s–90s Seoul market alley. Each panel is one shop's shelf section crowded with about 10 different objects in that shop's palette, photoreal, warm light, no text, logos or brands anywhere, no people.
Panels in order (top-left to bottom-right): 1 used-camera & photo shop (walnut, brass, leatherette); 2 electronics stall (beige plastic, PCB green, wire colours); 3 1990s computer shop (putty beige, mint tile, translucent plastics); 4 meter & switch parts shop (grey-green steel, bakelite, signal lamps); 5 print shop & art supplies (paper, kraft, riso inks); 6 letterpress workshop (dark walnut, brass, lead type, ink); 7 projection & film shop (gunmetal, film cans, blue light); 8 paint & pigment shop (bright paint cans, glass jars, white shelves); 9 sign workshop (enamel signs, galvanised steel, red neon).
```
