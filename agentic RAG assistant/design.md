# Design System: TEIR Lab

**Project:** Text Mining and Semantic Embedding for Automated Document Classification and Intelligent Information Retrieval  
**Source:** Adapted from `stitch-design-taste/DESIGN.md` and the UI/UX Pro Max academic-dashboard recommendation.

## Configuration

| Dial | Level | Project interpretation |
| --- | ---: | --- |
| Creativity | 7 | Editorial asymmetry and one embedded pipeline visual, without obscuring the research workflow |
| Density | 6 | A research workbench: evidence-rich, inspectable, but not a cockpit |
| Variance | 7 | Split heroes and asymmetric 2:1 / 3:2 grids; no generic equal-card marketing rows |
| Motion intent | 4 | Status pulse, skeleton shimmer, and short staggered entrances only |

## 1. Visual Theme & Atmosphere

An academic document-intelligence workbench that feels like a well-funded research lab: precise, calm, inspectable, and quietly premium. The interface should foreground corpus evidence, model decisions, and measured evaluation rather than chat theatrics. Layouts are grid-first and asymmetric. Every visual flourish must explain classification, retrieval, ranking, or evidence quality.

## 2. Color Palette & Roles

- **Research Canvas** (`#F8FAFC`) — application background
- **Pure Surface** (`#FFFFFF`) — raised work surfaces and primary content
- **Charcoal Ink** (`#18181B`) — primary copy; pure black is banned
- **Steel Secondary** (`#64748B`) — descriptions and metadata
- **Muted Slate** (`#94A3B8`) — timestamps and disabled content
- **Whisper Border** (`rgba(226,232,240,0.72)`) — structure and dividers
- **Electric Blue** (`#2563EB`) — the single accent for actions, focus, active states, and selected data
- **Deep Research Blue** (`#172554`) — sidebar and high-emphasis evidence surfaces
- **Evidence Tint** (`#EFF6FF`) — selected rows, classifications, and citation markers
- **Warning Amber** (`#B45309`) — sample/offline states only; never decorative
- **Destructive Rose** (`#BE123C`) — errors and destructive actions only

No purple, neon gradients, glow effects, or mixed green/blue accent systems.

## 3. Typography Rules

- **Display and body:** `Geist`, with `Avenir Next`, `Segoe UI`, and `Arial` as runtime fallbacks. Sans-serif only because this is software UI.
- **Mono:** `Geist Mono`, with `SFMono-Regular` and `Menlo` fallbacks for scores, ranks, model names, and timings.
- **Display:** `clamp(2.35rem, 5vw, 4.75rem)`, weight 700–760, line-height `0.98`, tracking `-0.055em`.
- **Body:** minimum `1rem` on mobile, line-height `1.65`, maximum measure `65ch`.
- **Labels:** minimum `0.75rem`; use uppercase sparingly for research metadata.
- **Banned:** Inter, generic serif fonts, body copy below `14px`, and fake scientific precision.

## 4. Component Styling

- **Primary buttons:** Electric Blue fill, white label, 48px minimum height, 16px radius. Active state uses `translateY(1px) scale(.99)`; never glow.
- **Secondary buttons:** white or transparent surface with whisper border and charcoal text.
- **Cards:** 24–40px radii only when elevation communicates hierarchy. Dense evidence uses divider-led rows instead of nested cards.
- **Inputs:** visible label or adjacent semantic heading, 52px minimum height, accent focus ring with 2px offset. Errors appear immediately below with recovery guidance.
- **Source rows:** title, grounded excerpt, location metadata, and dense/BM25/rerank scores must remain inspectable.
- **Loaders:** exact-layout skeleton shimmer. Circular spinners and three-dot loaders are banned.
- **Empty states:** explain what is missing and provide the next action.
- **Status:** color is paired with text/icon; never color-only.

## 5. Layout Principles

- Maximum content width `1400px`, centered, with responsive gutters of 16/32/64px.
- CSS Grid drives structural layout.
- Primary research view uses an asymmetric content/trace split.
- Heroes are left-aligned and include one embedded pipeline visual; centered heroes are banned.
- Feature summaries use a 2fr/1fr or 3fr/2fr composition, not three equal promotional cards.
- No overlapping content and no absolute-positioned text over imagery.
- Use `min-height: 100dvh`; fixed navigation must reserve its own space.

## 6. Motion & Interaction

- Interaction duration: 180–280ms with spring-like ease-out curves.
- Animate only `transform` and `opacity`.
- Status dots may pulse; skeletons may shimmer; document/evidence rows may enter with 45ms stagger.
- All motion stops under `prefers-reduced-motion`.
- Every clickable control is at least 44px and has visible hover, pressed, disabled, and focus-visible states.

## 7. Content Hierarchy

1. Exact academic project title and research purpose.
2. The classifier-aware pipeline and current corpus state.
3. User query and grounded answer.
4. Source/page evidence and transparent scoring.
5. Evaluation methodology; unmeasured metrics remain `—`.

## 8. Responsive Contract

- Validate at 375px, 768px, 1024px, and 1440px.
- Below 768px, every multi-column area becomes one column.
- No horizontal page scroll. Long model names and filenames wrap safely.
- Mobile controls remain at least 44px; body copy remains at least 16px.
- Secondary retrieval trace moves below the answer or is available through a clearly labeled control; core evidence is never hidden.

## 9. Banned Patterns

- No emojis, Inter, serif dashboard typography, pure black, purple AI gradients, or neon glows.
- No generic three-card marketing rows or centered hero.
- No overlapping elements, custom cursors, decorative charts, or unexplained color.
- No “seamless,” “revolutionize,” “next-gen,” or similar AI-marketing clichés.
- No invented model accuracy, Recall@K, MRR, nDCG, latency, or faithfulness scores.
- No decorative animation that competes with evidence.
- No “scroll to explore” filler.
