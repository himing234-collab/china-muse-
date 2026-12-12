"""New plate prompts for the v5 trial. Run: python3 plates/prompts.py | xargs ... (see gen.sh)."""
import json,sys
ARC=(" Wide 16:9 landscape photograph, crisp real materials, rich fine detail. Composition rule: the main convex curved edge "
     "runs across the full width like a horizon, highest at the horizontal centre at about half picture height, sloping down "
     "toward both sides and leaving the frame at the left and right edges. No text, no letters, no watermark, no border.")
P={
'qinghua_tex':("Unrolled flat artwork of the painted decoration of a Ming dynasty blue-and-white porcelain jar: dense hand-painted cobalt-blue "
  "lotus scroll (chanzhilian) with large lotus blossoms and curling vines on white glaze, brush strokes with darker pooled cobalt 'heaped and piled' spots. "
  "A thin double blue line and a band of ruyi-cloud lappets along the top; a band of upright lotus-petal panels along the bottom. "
  "Very wide panoramic strip, flat orthographic, perfectly even lighting, no shadows, no highlights, no perspective, no vignette, pattern continues edge to edge and repeats seamlessly left to right. No text."),
'qinghua_hand':("Extreme close-up in a Jingdezhen porcelain workshop. The broad rounded shoulder of a large blue-and-white porcelain jar fills the lower half; "
  "dense hand-painted cobalt-blue lotus scrolls and vines cover it right up to the crest. An artisan's hand comes down from the top edge of the frame holding a slim bamboo brush, "
  "its wet tip touching the crest of the jar slightly left of centre, drawing a fresh glistening cobalt line along the curve. Warm dark out-of-focus workshop background in the upper half. Side light, 100mm macro."+ARC),
'ink':("Flat scan of raw fibrous xuan paper with one single bold black Chinese ink brushstroke: a broad convex arch sweeping from the left edge to the right edge, "
  "saturated and wet at the left, breaking into dry-brush 'flying white' streaks at the right. Under the stroke a pale grey ink wash bleeds downward through the paper fibres and fills the lower half. "
  "Above the stroke warm ivory paper with a few tiny spattered ink dots and one small square cinnabar-red seal impression with an abstract geometric pattern at upper right."+ARC),
'greatwall':("Telephoto photograph of the Great Wall of China following the crest of one single smooth rounded mountain ridge. The ridge is the horizon arc. "
  "One stone watchtower stands exactly on the ridge a little left of centre and rises into the sky. Autumn slope of red and ochre foliage fills the lower half. Pale hazy apricot dawn sky above."+ARC),
'caisson':("Looking straight up into the painted wooden caisson ceiling (zaojing) of a Chinese imperial hall. Concentric rings of gilded dragons, blue-green-gold polychrome dougong brackets and cloud patterns fill the entire frame edge to edge. "
  "One thick gilded circular ring is framed so that its upper arc crosses the picture at half height as a convex curve; inside the ring (lower half) a coiled golden dragon relief; outside it (upper half) dense radiating painted brackets in malachite green, ultramarine and vermilion."+ARC),
'go':("Macro photograph at board level of a single glossy black Go (weiqi) stone lying on a golden kaya-wood Go board. The stone is enormous in the foreground: its smooth lens-shaped top is the horizon arc and its black body fills the lower half, with a soft window reflection. "
  "Behind and above it the board recedes: crisp black grid lines run in perspective across the whole upper half, with several out-of-focus white and black stones sitting on intersections."+ARC),
'lantern':("Night photograph at a Chinese lantern festival. The rounded top of one very large glowing red silk lantern with fine golden ribs fills the lower half; its crown is the horizon arc. "
  "The entire upper half is filled with dozens of smaller glowing red lanterns hanging at different depths, out of focus, against a deep indigo night."+ARC),
'panda':("Photograph from directly behind a giant panda sitting in a bamboo grove. Tight crop: the top of its white furry head is the horizon arc filling the lower half with dense white fur, "
  "and its two round black furry ears stick up above the curve, one left of centre and one right of centre. Soft out-of-focus green bamboo above. Every hair visible, backlit rim of fur."+ARC),
'dunhuang':("Flat scan of an ancient Dunhuang cave mural, mineral pigments on cracked flaking plaster: malachite green, azurite blue, cinnabar red, ochre, white. "
  "A broad arched band of striped colours (like a halo edge) crosses the picture at half height as a convex curve. Above it two flying apsaras (feitian) with long streaming ribbons glide across the whole upper half; "
  "below it lotus petals and flame patterns fill the lower half. Aged, abraded, authentic Tang dynasty painting style."+ARC),
'tiehua':("Long-exposure night photograph of Chinese molten-iron fireworks (da tie hua). The dark silhouette of a rounded hilltop with a tiny wooden frame fills the lower half as a black convex horizon. "
  "From its crest thousands of golden-orange spark trails burst upward and outward and fill the entire upper half, falling in arcs. Deep black-blue sky."+ARC),
'umbrella':("Close photograph of a traditional Chinese oil-paper umbrella seen from the side, slightly below. The scarlet translucent paper canopy fills the lower half, sunlight shining through it, "
  "dark bamboo ribs fanning out beneath the paper like spokes; the canopy's upper edge is the horizon arc. Flat saturated teal wall above."+ARC),
'drum':("Low side-on photograph of a huge red Chinese war drum on a dark stage. The near rim of the pale ox-hide drumhead is the horizon arc; below it the vermilion lacquered barrel with a row of round brass studs following the rim. "
  "Two wooden drumsticks trailing red silk tassels, held by two hands entering from the top edge, are frozen just above the drumhead near the centre, about to strike. Black background, hard side light, dust in the air."+ARC),
'bamboo':("Photograph in a moso bamboo forest in morning mist. A moss-covered arched stone footbridge parapet fills the lower half, its curved top is the horizon arc. "
  "The entire upper half is filled edge to edge with tall straight green bamboo culms like dense vertical stripes, pale mist between them."+ARC),
'cablebridge':("Graphic telephoto photograph of a modern Chinese cable-stayed bridge at blue hour. The gently arched bridge deck with a thin line of warm lights is the horizon arc. "
  "Fans of white steel stay cables rise diagonally from the deck and run out through the top edge of the frame, crossing the whole upper half as fine straight lines. Flat blue-grey haze sky, river fog and darkness below the deck. Minimal, precise."+ARC),
'dragon':("Night photograph of a Chinese dragon dance. The long golden-scaled cloth body of the dragon forms one great arch across the frame; its scaled back is the horizon arc, glowing from within, with red and gold fringe hanging below and bamboo carrying poles in the dark lower half. "
  "In the upper right the dragon's head with horns, whiskers and open mouth rears above the curve. Sparks and smoke in the deep blue-black air."+ARC),
'robe':("Extreme macro of Qing dynasty imperial dragon robe silk embroidery. The 'sea water and cliffs' border: concentric rainbow-striped rolling wave arcs in blue, green, coral, white and gold thread fill the lower half, the top wave crest is the horizon arc. "
  "Above it, on imperial yellow satin, a five-clawed dragon's claw and curling five-colour clouds with couched gold thread fill the upper half. Raking light shows every stitch."+ARC),
}
if __name__=='__main__':
    json.dump(P,open(sys.argv[1],'w'),ensure_ascii=False,indent=1)
