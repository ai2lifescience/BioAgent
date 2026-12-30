# Pipeline Agent figure generation prompts

## Current figure

The [source SVG](system_architecture_with_results.svg) places **Biological
Data Viewers** below the Intelligent workspace. Keep **Pipeline inputs** and
**Result viewers** as the two destinations in the workspace, with the original
bar chart icon beside **Result viewers**.

The `#biological-data-viewers` group contains the heading and the
`#viewer-examples` grid. It uses the illustrations, colors and order from
[Figure 3](figure3_research_workflows.svg). Each title names the data or
output a researcher can inspect. Keep the twelve examples in these three rows.

| First column | Second column | Third column | Fourth column |
| --- | --- | --- | --- |
| Assembled contigs | Genome tracks | Gene annotations | Molecular typing |
| Growth rate | Relative abundance | Taxonomic profiles | Phylogenetic trees |
| Variant risk | Molecular tracing | Code and figures | Research reports |

The main diagram uses Lato with Arial as a fallback. Set the five section
headings **LLM**, **Harness**, **Tools**, **Intelligent workspace** and
**Biological Data Viewers** in 46 px Lato Black (weight 900). The panel fills are
`#E8F2FD` for LLM, `#F4EEFD` for Harness, `#EBF9F6` for Tools, and
`#EAF3FC` for the workspace. The SVG embeds the researcher, protein and
literature artwork. Clip paths keep each illustration in its own viewport.

The [web PNG](system_architecture_with_results.png) is 1,600 × 1,688 pixels.
The [print PDF](system_architecture_with_results.pdf) measures 180 × 189.9 mm
and embeds Lato. The [600 dpi PNG](system_architecture_with_results_600dpi.png)
is 4,252 × 4,486 pixels. The original viewer reference below documents an
earlier version.

## Historical prompts

The prompts below document earlier versions. Follow the current figure
instructions above for the panel color, chart labels, and layout.

<details>
<summary>ImageGen prompts for the layout draft and final illustrations</summary>

The layout draft used the prior v7 figure and the viewer reference as inputs.
The earlier SVG embedded the original viewer image to preserve the plotted values.

```text
Edit the Pipeline Agent scientific figure in image 1. Image 1 is the design to preserve. Image 2 is a finished, exact replacement panel for the bottom of image 1. Produce ONE outstanding, crisp journal-quality landscape diagram. Make only these three changes.

First, even out the blotchy colors everywhere. Every large colored region should look like a single perfectly uniform solid-color vector fill from edge to edge, including the corners. The canvas and all inter-panel spaces are solid clean pure white. Very pale powder blue #E8F2FD for the LLM panel, pale lavender #F4EEFD for Harness, pale mint #EBF9F6 for Tools and the lightest mist blue #EAF3FC for Intelligent workspace. Retain the restrained soft colors of the original. Use uniform solid navy #193854 for headings and captions, solid medium blue for LLM, solid violet for Harness, solid teal for Tools, and consistent thin slate-blue arrows. Keep letters one even color throughout the letterforms. The circle arrows around the gear should be a single even purple color. Give the icon fills a smooth uniform color. No gradients or fades, no textured paper, shadows, mottling, highlights, speckles, banding, streaks, lighting effects or edge darkening. Crisp anti-aliased flat vector style. Preserve all margins and leave some clean white space above the title.

Second, in the Bioinformatics cell in Tools, keep the DNA double helix at left, and completely replace the scribbly blob next to it with a beautiful, instantly recognizable miniature protein ribbon diagram. Draw a compact well-folded globular protein with two distinct coiled alpha helices made of broad blue spiraling ribbon, a small folded sheet of two or three flat arrow-shaped beta strands in teal, and slender connecting loops. The loops join the secondary structures to form a connected folded ribbon. A precise textbook molecular cartoon with simple clean shapes readable at this small size. Two or three flat shades of blue and teal provide depth. No outline around the whole molecule, no brain shape, cloud, random squiggles or balls. Keep the two icons distinct above the word “Bioinformatics”.

Third, keep the centered heading “Interactive results” once. Remove ALL existing charts below that heading and insert the full sheet in image 2 verbatim in their place. Preserve the entire 1600 × 552 reference as a single uniformly scaled intact insert. Give it the same width as the Intelligent workspace panel and adequate height without squishing the plots. Extend the bottom of the canvas a little as needed, maintaining an overall landscape format of approximately 1.2:1. Copy the white background, three thin light blue-gray vertical dividers, one light horizontal divider, and all eight plots with perfectly flat colors, uniform bars, readable dark navy labels and no surrounding frame. Retain the colored KEY next to the taxonomy ring from image 2, the blank blue QC header and empty light boxes, and the column names “Identity”, “Coverage”, “Risk” on the AMR table. No gridlines in the PCA scatter. Keep the orange vertical dashed line in Segment coverage. Captions left to right on top are exactly “PCA”, “Phylogenetic tree”, “Taxonomy profile”, “Abundance matrix”. Bottom captions are “Variant risk”, “Segment coverage”, “QC report”, “AMR hits table”. No extra text.

Everything else in image 1 must stay the same. Preserve the exact top equation, the small researcher with glasses resting her chin on her hand at the laptop, the dashed bidirectional link, the three upper modules and all their captions, icons, arrows and arrow directions. Preserve the whole Intelligent workspace section with its file routing fork. Keep the original text spelling, letter case and spacing with NO dots between words or after DeepSeek. Keep “AutoGraph”, “MCP integration” and all other labels exactly as shown. No additional content. Ensure the complete figure fits with tidy even margins, no cropping.
```

The illustration prompt used the layout draft as its reference.

```text
Extract and refine TWO individual scientific illustrations from the supplied Pipeline Agent figure as one transparent PNG asset sheet for typesetting the diagram. Output a sparse 2:1 wide landscape canvas with transparent background and absolutely NO text or panels or additional imagery. Only two illustrations side by side, lots of clear air between them. The LEFT half contains the entire illustration of the specific small scientist in the supplied figure working at her laptop, exactly the same identity, colors and thoughtful pose, including her hand under her chin, round navy glasses, warm peach complexion and subtle smile, dark side-swept hair with a neat low bun, white lab coat over a teal blouse, and the full open slate blue laptop with white dot. The scientist sits behind a single thin horizontal desktop baseline under both figure and laptop. No furniture. Delicately inked, neat, attractive illustration with clean flat fills for a scientific paper. Frame the complete head and laptop with plenty of clear margin. The RIGHT half contains ONLY ONE isolated globular protein ribbon diagram based on the small blue and teal protein from the supplied illustration. A beautifully simple textbook molecular cartoon with two flat coiled sky-blue ribbon alpha helices showing alternating medium-blue front and darker blue reverse, a structured central set of three teal arrow-shaped beta strands arranged side by side, all connected with fine, purposeful curved navy loops. Clear legible ribbon shapes and clean silhouettes, optimized for a small size. No DNA, no letters, no symbols, no drop shadows. Visually balance the two isolated elements, centered at x=25% and x=75%, with generous transparent padding at the canvas edges and a completely blank central gutter. Keep them separated. Do not copy any of the background panels or other parts of the figure. Use the line art, color and character style of the input.
```

</details>

## Label spacing

The first v7 export was a 1448 × 1086 PNG. The
built-in ImageGen tool edited v6 to replace
separator dots with spaces and remove the trailing dots after DeepSeek.

<details>
<summary>Label spacing edit prompt</summary>

```text
Perform one surgical punctuation edit to this existing scientific infographic. Return the entire 1448 × 1086 diagram. Erase every small midline separator dot between words, plus all trailing dots immediately after DeepSeek. The ONLY edits are the five text lines specified below. In each line keep three distinct text groups on the SAME horizontal baseline, separated by a generous empty space. Use whitespace alone. No separator characters at all. No bullets, punctuation, periods, ellipsis, commas, dashes, bars or extra symbols. Leave all letters complete.

The five corrected lines must read exactly as follows, with wide blank spaces between the three groups.

1. Beneath Human in the loop
“Goals    Feedback    Approvals”

2. Beneath the LLM heading
“Understand intent    Plan    Interpret”

3. Beneath the Harness heading
“Coordinate    Execute    Iterate”

4. The list of model names at the bottom of the blue LLM panel
“GPT     Gemini     DeepSeek”
Center that row of exactly three names in the blue panel. The last visible character on that line must be the k in DeepSeek. Leave the space to its right completely clear.

5. Under Files & data in Intelligent workspace
“Uploaded   Intermediate   Generated”

Treat all other areas as locked. Keep the existing typeface, font sizes, letter case, alignment, all illustrations and icons, thoughtful researcher, diagram connectors, white space, pale pastel panels, the top equation with its plus and equals signs, and the vivid colors of the entire Interactive results section identical to the input. Preserve the dots on letters such as i, the neural network nodes, the colored plot markers, the tree tips, all points of data and every graphical symbol. Preserve all eight plot labels exactly, including PCA. No changes whatsoever to the bottom section. No global color changes or contrast enhancement. Do not crop or add any content.
```

</details>

## Soft panels and vivid results

For v6, the built-in ImageGen tool combined the eight results from v4
with the softer architecture and workspace colors from v5.

<details>
<summary>Results palette edit prompt</summary>

```text
Edit Image 1. Only lighten the background fills and ink colors of the UPPER region, from the top of the canvas down through the Intelligent workspace strip, to match the gentle pastel tones shown in Image 2. Preserve everything else from Image 1.

Please protect the whole lower section “Interactive results” of Image 1 like a locked, uneditable layer. Retain the exact source pixels across the entire bottom 35 percent of image 1, including the heading and all eight miniatures and labels. Keep their precise existing hues, saturation, contrast, strokes and white space. No increased saturation, sharpening or global color grading. The first caption is “PCA”.

The TOP area only should have the soft tones of Image 2. Very pale powder blue #E8F2FD behind LLM, pale lavender #F4EEFD behind Harness, faint mint #EBF9F6 behind Tools, pale mist blue #EAF3FC behind Intelligent workspace, and soft navy #1E355D ink. Preserve the figure's exact composition, researcher, arrows, chart shapes, fonts, all labels, proportions, alignment and margins. No additional content. Return the entire 1448 × 1086 diagram, 4:3 aspect ratio.
```

</details>

## Soft color palette

For v5, the built-in ImageGen tool used v4 for the layout and the
[original figure](system_architecture.png) for the
palette. The chart colors extend the original palette with muted coral,
ochre, sage, and teal.

<details>
<summary>Color edit prompt</summary>

```text
Color correction only. Return the entire scientific architecture figure in Image 1, same landscape 4:3 aspect ratio, same dimensions, with the gentle low-saturation publication palette of Image 2.

Image 1 is the only source for artwork, composition, typography, labels and charts. Image 2 is ONLY a color swatch reference. Match the airy, delicate printed appearance of Image 2. Maintain a paper-white canvas and sharp, readable shapes. Soften the color contrast through lighter inks and muted fills while preserving crisp text and fine strokes.

Use these colors sampled from Image 2 throughout Image 1. The large panel backgrounds should be much closer to white, only a breath of color. LLM pale powder blue #E8F2FD, Harness pale lavender #F4EEFD, Tools faint mint #EBF9F6, Intelligent workspace lightest mist blue #EAF3FC. Use the original reference's softened navy #1E355D for the dark headings and captions, slate blue #3D567C for arrows and supporting text instead of inky black. Use the reference title colors muted cornflower #3D70AF for LLM, gentle violet #6E3DA1 for Harness, deep petrol teal #166276 for Tools. Recolor the outlines of the icons and network in harmonious soft blue and violet inks, keeping definition. Keep the warm skin tones and gentle blue shadows of the researcher, the glasses and her thoughtful hand-under-chin pose. A muted pale honey folder. Keep the full Results area white and the dividers light silver-blue.

Soften ALL eight charts in the bottom grid as carefully as the top illustration. Their colors should look like harmonious, muted scientific print inks, especially the bright red, green, orange and turquoise marks. Use dusty coral #D78780, warm ochre #DFB571, eucalyptus #7DAE92, muted teal #61A29F, soft steel blue #7197C0, and dusty lilac #A896C1. Maintain distinction of categories and consistent hues across panels. No neon or primary brights, no harsh blacks. Avoid loss of definition, blur, fog, gray veils, artificial texture or drop shadows. Keep text dark enough for print.

Strictly preserve every part of Image 1 except its palette. Preserve all margins and positions, the exact researcher and laptop without a speech balloon, the three matched panel heights, all icons and lettering, all arrows and their directions, AutoGraph, the single-fork Intelligent workspace strip, and the unchanged white four-column two-row results grid. Keep the exact labels “PCA”, “Phylogenetic tree”, “Taxonomy profile”, “Abundance matrix”, “Variant risk”, “Segment coverage”, “QC report”, “AMR hits table”. No edits to labels, charts, shapes or layout. Do not copy any content or layout from Image 2.
```

</details>

## Researcher illustration

For v4, the built-in ImageGen tool kept the layout from v3 and used the
researcher in v2 as a reference for the pose and expression.

<details>
<summary>Researcher edit prompt</summary>

```text
Make ONE very localized edit to image 1, the 1448 × 1086 scientific figure with a white results grid. Use image 2 only as the reference for the small researcher illustration at the top. Return the entire image 1 at its original 4:3 aspect ratio.

Replace just the little researcher and laptop next to “Human in the loop” in image 1 with the same warm, thoughtfully posed scientist from image 2. Restrict changes to the small area between the top equation and the panels, at approximately x=552–715 and y=60–157 in image 1. Match the pose from image 2 closely. A female researcher in three-quarter view looking attentively down toward her open slate-blue laptop, one hand resting naturally under the chin, elbow on the desk, warm peach complexion and a subtle smile, round navy glasses, dark hair neatly swept into a low bun, crisp white lab coat over a teal blouse. Delicate fine ink contours, subtle soft blue shading and natural features, like the detailed editorial illustration in image 2. Keep the laptop along the original baseline. Keep clear space above her head. Do not include the speech balloon, dialogue, or extra labels from image 2.

Every other part of image 1 must remain unchanged, including the equation, the two lines of human-in-the-loop text, the dashed bidirectional arrow, the LLM, Harness and Tools regions with all existing icons and arrows, the single-fork Intelligent workspace strip, and the white Interactive results grid and all eight plots. Keep all lettering, spacing, alignment, colors and margins identical to image 1. In particular preserve the exact first caption “PCA” and keep “Taxonomy profile”, “Abundance matrix”, “Variant risk”. No additional elements, no changes to any text, no cropping or zooming.
```

</details>

## Publication layout

The built-in ImageGen tool used v2 as the reference for v3. The revised
layout shows a single file routing decision and eight
schematic examples. The plots illustrate viewer types. Their marks do not
represent exact sample counts or values.

<details>
<summary>Publication layout edit prompt</summary>

```text
Redesign the provided Pipeline Agent figure for a computational biology journal. Deliver ONE polished, restrained, high-resolution scientific diagram, landscape 4:3, pure white canvas, with comfortable white margins on every side. The reference gives content, arrow meanings, and plot types. Improve its layout substantially. Aim for the clarity and craft of a professionally typeset journal figure with flat vector line illustrations. Reduce visual noise and use a strict consistent grid.

Art direction
Use one humanist sans serif with crisp, dark navy text, medium weight labels, semibold headings and regular secondary text. All captions readable. Use flat, very light powder blue, lavender and pale mint tints for LLM, Harness and Tools respectively, muted accents in those same three colors, slender slate-blue arrows, small consistent arrowheads, restrained teal, orange and coral chart accents. Draw all illustrations as elegant, precise scientific line icons with matching stroke weights, small areas of solid color and no effects. No glossy effects, gradients, shadows, thick outlines, rounded button shapes, nested boxes, floating cards or beige dashboard background. Generous white space and perfectly aligned text baselines. Do not copy the heavy type or crowded margins of the reference. Fill the canvas with the figure while leaving clean margins.

Top
Keep the exact equation “Pipeline Agent = LLM + Harness + Tools” once at the top, with LLM in blue, Harness in muted violet, Tools in deep teal. Under the equation, center a small, simple outline researcher at a laptop beside “Human in the loop” and “Goals · Feedback · Approvals”. Omit the speech bubble. Connect the human to Harness only with a short dashed two-way vertical arrow.

Main architecture
Place three equal-height pastel panels in a level horizontal row. Match their top and bottom edges and align all headings. Use no inner tiles. Left “LLM”, “Understand intent · Plan · Interpret”, clean three-layer network diagram leading to a set of small plan sheets, and an understated line of model names “GPT · Gemini · DeepSeek · …”. Center “Harness”, “Coordinate · Execute · Iterate”, a modest central gear with circular arrows and four small evenly spaced labeled outline icons “Agent loop”, “Handoffs”, “Context & memory”, “MCP integration”. Right “Tools”, a neat 2 by 2 array of icons with one caption per icon, DNA and protein “Bioinformatics”, workflow and server “Computational pipelines”, books and magnifier “Knowledge system”, branching and rejoining DAG “AutoGraph”. Remove all tiny explanatory lines inside Tools.
In the left gap between panels draw a right arrow labeled “Select actions” and a left arrow labeled “Return observations”. In the right gap draw a right arrow labeled “Call tools” and a left arrow labeled “Return results”. Keep arrows separate from labels. Keep just ONE short centered arrow pointing DOWN from Harness to workspace. No connectors from LLM or Tools down to workspace.

Middle — clean, simple workspace
One full-width, shallow very pale blue-grey strip with the centered heading “Intelligent workspace”. Below it draw just one elegant left-to-right flow aligned on ONE common horizontal axis with balanced spacing. At left a SINGLE folder with a sheet of paper beside the label “Files & data” and smaller subline “Uploaded · Intermediate · Generated”. Straight arrow right into the center label “File routing” with the smaller subline “By file type and schema”. From here a SINGLE fine fork with two right-facing arrowheads leads to TWO short, left-aligned stacked destinations at right, top a small workflow icon beside “Pipeline inputs”, bottom a small display icon beside “Result viewers”. No enclosing boxes. No other icons, duplicate fork, extra labels or extra arrows. Center the three groups under the three upper panels. One small downward arrow from middle of workspace to results.

Bottom — unified scientific multipanel figure
Centered heading “Interactive results” above an airy 4-column × 2-row grid of exactly EIGHT mini plots on WHITE. Use only delicate pale grey hairlines as separators between columns and rows. No individual boxed cards. All eight miniatures have equal visual weight, same height and ample padding. Each has one centered caption below, same text size and weight throughout. Keep plot types and arrangement from reference but USE THE NEW CAPTIONS below EXACTLY. Omit plot internals such as tiny text, invented numbers and axis labels.
Row 1 left to right
1. “PCA” — exactly these three letters in order P then C then A. Three colored clusters of scatter points on thin x and y axes.
2. “Phylogenetic tree” — precise rectangular dendrogram with colored tips.
3. “Taxonomy profile” — multicolor segmented ring with white center.
4. “Abundance matrix” — equal-height stacked composition bars with aligned baseline.
Row 2 left to right
5. “Variant risk” — colorful lollipop markers on a horizontal track.
6. “Segment coverage” — eight horizontal bars, seven teal and one short coral, vertical dashed threshold.
7. “QC report” — simplified report with navy header and teal and amber status rows.
8. “AMR hits table” — small three-column data table with blue and teal data bars and colored risk dots.

No extra footer, no numbering, no watermark. Do not use any of the old captions “Cohort PCA”, “Taxonomic sunburst”, “Cohort abundance” or “Variant lollipop”. Spell the new first caption “PCA”. Verify all labels and diagram relationships. Render at the highest native resolution.
```

</details>

## Intelligent workspace and interactive results

The built-in ImageGen tool created v2 using two references in this order.

1. The [original architecture figure](system_architecture.png) supplied the
   upper panels and visual style.
2. The [viewer reference](system_architecture_viewer_reference.png) supplied
   the layout and chart shapes for the results gallery. It uses simplified
   illustrations based on the eight synthetic files in the **Visualization Suite
   Showcase (All Viewers)** session. The miniatures illustrate the viewers and
   omit individual records and most labels.

### Edit prompt

```text
Edit the scientific infographic in image 1 for the Pipeline2Agent README. Image 1 is the architecture figure to revise. Image 2 is the visual reference for the eight small charts in the new bottom section. Make ONE cohesive high-resolution publication-quality landscape diagram, approximately 4:3 aspect ratio, with a white canvas and clean margins. Extend the canvas vertically so that the lower half has plenty of space. Use the same polished vector-like scientific illustration, typography, fine dark-navy strokes, flat pastel blue, lavender and mint fills as image 1. No watermark.

Preserve the upper architecture of image 1 with high fidelity, including the equation “Pipeline Agent = LLM + Harness + Tools” once at the top, the researcher with “Human in the loop” and “Goals · Feedback · Approvals”, the dashed feedback link, the illustrated LLM, Harness and Tools panels and all their original text and icons, except for the bottom right cell within Tools. Preserve the two pairs of horizontal arrows with correct arrowheads and labels between LLM, Harness and Tools. Keep the network, model chips, central gear, loop, handoffs, memory and plug icons. Keep the Bioinformatics, Computational pipelines and Knowledge system cells.

Change ONLY these elements:
1. In Tools, replace the entire bottom right “Files & data” cell with “AutoGraph”. Draw a simple elegant workflow graph with one starting node branching to two parallel connected tasks and rejoining at a final checked node, and the short caption “Plan pipeline workflows”.
2. Remove BOTH curved blue arrows below LLM and Tools entirely. There must be NO line or arrow from LLM or Tools down into the workspace. Keep a single short straight downward navy arrow directly from the center of Harness into the new workspace. White space below LLM and Tools.
3. Replace the small Sandbox workspace with a generous nearly full-width light ice-blue band, heading “Intelligent workspace” centered in dark navy. Inside, show a clear left-to-right routing diagram. On the left place a yellow folder, document, spreadsheet and chart icons taken from the old Files & data illustration with the bold label “Files & data” and sublabel “Uploaded · Intermediate · Generated”. One right-pointing arrow leads to the center “File routing” with a small branching icon and sublabel “Detect file type and schema”. From this center a single clean fork splits to TWO rightward arrows terminating in two stacked rows on the right, one with a tiny workflow icon and the exact text “Match files to pipeline inputs”, the other with a small plot icon and the exact text “Open results in matching viewers”. These arrows stay inside the band. Never write “Sandbox”. Avoid extra text.
4. Keep one short navy arrow downward from the center of the workspace to the final results module. DELETE the old little report footer. The last third of the entire figure must be a substantial full-width results gallery, just as wide as the workspace, with a very pale warm ivory background and heading “Interactive results” centered. Place exactly EIGHT equally sized white cards in a strictly aligned 4-column × 2-row grid as in image 2. Reproduce the eight distinct chart thumbnails and their labels from image 2 faithfully. Use the available area for large crisp miniatures, with the caption in bold navy below each chart.
First row left to right: “Cohort PCA” (three separated green, orange and red scatter clusters), “Phylogenetic tree” (rectangular branching tree with twelve colored tips), “Taxonomic sunburst” (multicolor segmented ring and small key), “Cohort abundance” (24 multicolor stacked vertical bars).
Second row left to right: “Variant lollipop” (colored round heads on thin vertical stems on a horizontal track), “Segment coverage” (eight horizontal depth bars, seven teal with last bar short and coral, dashed vertical threshold), “QC report” (blue report header, summary boxes and tiny teal and amber status rows), “AMR hits table” (columns “Identity”, “Coverage”, “Risk” with data bars and red, amber, green badges). Use abstract strokes for miniature table rows. Do not invent numbers, labels, or pseudo-text inside the charts. No other cards or footer.

Give all labels excellent legibility and check exact spelling. Avoid shadows, textures, excessive decoration, overlapping text, cropped panels or tangled arrows. Preserve the original hierarchy of the top three modules while making the bottom two sections feel unified and easy to read.
```

## Original figure

Consolidated generation brief for the approved design. The figure was created with the built-in image generation tool and refined through referenced-image edits, including `good color style.png` as a palette and typography reference. The final version is [system_architecture.png](system_architecture.png). It has no separate title, uses a simplified feed-forward LLM network, corrected Harness icons, a soft publication palette, additional title breathing room, an unboxed Files & data chart, borderless Sandbox workspace and Results panels, a plain y-axis on the bottom bar chart, and the label "Sandbox workspace".

Use case: scientific-educational.
Create a BRAND NEW, beautifully art-directed scientific publication architecture figure for a bioinformatics pipeline agent. Generate the image from scratch. No reference images. The intended result is a polished journal graphical abstract with professional scientific illustrations, not a generic slide or a wall of boxes. Landscape approximately 16:9, high resolution, white background, generous whitespace, crisp legible typography, restrained flat colors and delicate vector-like scientific linework.

CORE MESSAGE, prominent exact equation, with no separate title above it:
"Pipeline Agent = LLM + Harness + Tools"

Composition: a coherent, balanced left-to-right architecture with THREE clearly distinguished main regions, LLM on left, Harness in center, Tools on right. The Harness is the coordination hub, with meaningful bidirectional arrows between LLM and Harness, and between Harness and Tools. Above the hub, a small researcher illustration provides human interaction and oversight. Below, a narrow shared workspace and results area makes the real-file workflow tangible. Do not put numbers on the components. Use elegant scientific illustrations as the primary communication, only short labels; no bullet paragraphs. Architectural relationships must be simple and unambiguous. All labels sit clearly outside arrows; no overlapping lines or dangling connections.

Visual style: exceptional editorial design for a computational biology paper, guided by the soft palette and typography of `good color style.png`. Fine, consistent strokes; dark navy text; powder blue for LLM, pale lavender for Harness, muted mint for Tools, and restrained warm accents only where needed. Use low-saturation fills and medium-blue scientific illustrations; avoid bright cyan, neon teal, saturated violet, harsh orange, glossy gradients and heavy shadows. Use one consistent humanist sans-serif family with comfortable spacing, semibold headings, medium section labels, regular explanatory text, deep slate/navy primary text and subdued slate blue-gray secondary text. Keep the main equation accents muted. Restrained pale tinted regions, visually open rather than thick closed boxes. Draw purposeful scientific icons with detail and craftsmanship: a symmetric, evenly spaced neural-network motif and branching plan for LLM; an orchestration/feedback motif for Harness; DNA and protein ribbon, workflow DAG with compute nodes, indexed literature, and files/chart for Tools. These are conceptual illustrations, not data plots and not decorations. White space, hierarchy and balance matter more than volume of labels. Avoid robot heads, cartoon brains, glowing sci-fi, dark backgrounds, dashboards, stock clip art, oversized title banners, excessive shadows, 3D isometric blocks, pseudo-code, microscopic text, logos, watermarks.

REGION CONTENT:
1. Heading "LLM". A simple, balanced feed-forward network with three evenly spaced nodes in each of three aligned columns: input, hidden, output. Use only adjacent-column connections, thin consistent strokes, no dense web or crossing spaghetti, and no arrowheads inside the network. Add one clear right-pointing arrow from the network toward the branching plan cards; no reversed or stray arrowheads. Short label "Understand intent · Plan · Interpret".
Under it, a tasteful row of simple model chips labeled "GPT", "Gemini", "DeepSeek", and "…". Use distinct but harmonious low-saturation tones: soft powder blue for GPT, muted sage green for Gemini, soft muted lavender-blue for DeepSeek, and very pale slate blue for the ellipsis chip. Keep dark navy text, equal chip heights, rounded corners, alignment and consistent spacing. Do not add any caption below the chips.

2. Heading "Harness". Subtitle "Coordinate · Execute · Iterate". Central orchestration illustration, with four compact labeled support motifs:
"Agent loop", "Handoffs", "Context & memory", "MCP integration".
Use small conceptual icons: circular arrows for Agent loop and layered documents or a memory stack for Context & memory. Handoffs uses two matching, clearly separated agent bust outlines connected by one right-pointing transfer arrow: one circular head and a symmetric shoulder outline per agent, no extra bodies, malformed branches or arrow intersections. MCP integration uses a simple plug-and-socket interface: two complementary connector halves aligned horizontally with matching contacts and short straight cable stems, no stray segments or tangled loops. These are conceptual symbols, not official logos. Match all four icons in scale, purple stroke weight and pale lavender circular backing. Remove the old labels "Sessions", "Guardrails", "Job execution", and "Progress" completely.
The LLM selects actions; the harness coordinates and executes calls and returns observations. Show a visible iterative feedback relationship, not a single one-way conveyor.
Above Harness: a refined researcher silhouette with a tiny chat bubble, labeled "Human in the loop", with short sublabel "Goals · Feedback · Approvals".
Use a clean dashed bidirectional link from this researcher to Harness, showing approval and feedback; the user is outside the automated agent.

3. Heading "Tools". Four clearly separated, beautifully illustrated compact groups, arranged as a spacious 2-by-2 cluster, connected as siblings to the same tool interface:
"Bioinformatics" with DNA/protein icon and sublabel "Sequences · Structures · Databases".
"Computational pipelines" with workflow DAG and compute icon, sublabel "Compute-intensive workflows", and a readable small line "Shell · Snakemake · Nextflow · WDL".
"Knowledge system" with a reference-document/index icon and sublabel "Collect · Organize · Retrieve · Cite".
"Files & data" with actual document/table/plot icons and sublabel "Inspect · Analyze · Create".
Pipelines and knowledge are tools, not extra peers in the core equation.

BASE:
Under Harness and Tools, an understated connected workspace motif with a folder and input/output files. Label "Sandbox workspace" and a smaller line "Uploaded files → Analysis → Generated files". Use a pale fill but no enclosing border, outline, rim or shadow.
This represents real files in session workspaces, not cloud-only abstract data. Keep workspace visually subordinate to the three core regions.
At bottom, a concise results area with a report, citation markers, and a small chart illustration, labeled "Answers · Evidence · Reports · Results".
Use a pale warm fill but no enclosing border, outline, rim or shadow around the Results panel.
The bottom bar chart must have plain vertical and horizontal axes with flat endpoints and no axis arrowheads. All bars share one baseline, consistent widths, and even spacing. Preserve the separate downward architectural connector from the workspace to the results panel.
The small chart icon in the lower-right "Files & data" group should be an unboxed, minimal bar-chart symbol: a simple flat baseline and left axis, evenly spaced bars and a subtle trend line, with no enclosing rectangle, no stray segments and no arrowheads. Keep it visually consistent with the adjacent document and table icons.
The outputs must read as the product of the coordinated agent, not as evidence that the diagram itself contains experimental results.

Scientific fidelity: this architecture supports long computational jobs, knowledge retrieval with citations, actual file operations, replaceable LLM backends, multi-agent handoffs, context and memory management, MCP-based external protocol integration, and human approval at defined control points. Do not imply all operations require approval or claim automatic scientific validation. Do not add a specialist-agent swarm or extra infrastructure detail.
Render every supplied label correctly. Ensure a beautiful, publication-quality, simple-to-follow figure that remains readable when reduced.
Refine the illustration with crisp strokes, consistent line weights, aligned typography, evenly spaced network nodes, tidy document and table details, and clearly connected workflow nodes. Check that every label is spelled correctly and that arrows match the intended direction without crossing text. Request the highest available native landscape resolution; record the actual output dimensions rather than treating the requested resolution as guaranteed.
