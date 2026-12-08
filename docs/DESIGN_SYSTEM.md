# GRAO / Workshop identity

The previous dark SCADA interface hid useful decisions behind tiny text, uppercase labels and competing actions. This revision takes its identity from equipment nameplates, electrical isolators and shift-planning sheets.

Design research included [Anthropic Frontend Design](https://github.com/anthropics/skills/tree/main/skills/frontend-design), [UI/UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), and [Carbon color roles](https://www.carbondesignsystem.com/building-blocks/foundations/color/overview). The installed skills informed visual hierarchy, manufacturing workspace patterns, accessibility and interaction design. The identity and machine illustrations are specific to GRAO.

| Role | Color |
| --- | --- |
| Workshop canvas | #F3F4EF |
| Paper | #FFFFFF |
| Graphite | #252B2D |
| Isolator orange | #B94720 |
| Blueprint ink | #335A81 |
| Verified green | #28604A |

Public Sans carries readable body text and controls. Barlow Condensed references machine lettering in the wordmark, page titles and key figures. JetBrains Mono is reserved for literal hashes and time values. Normal body text is 14-16 px; supporting labels 12 px. Corners follow hierarchy rather than applying the same rounded card everywhere.

```text
Navigation rail | Workspace / shift              Mode / connection
                | View title                     Main actions
                | Next decision, context and one next-step action
                | Working diagram or evidence / supporting state
                | Detailed dispatch table or review registry
```

The overview's memorable element is the plant wiring sheet, with purposeful machine drawings and numbered equipment nameplates. Other views prioritize evidence and the task at hand. All content aligns to a stable left edge.

UX requirements: deep-linkable views and browser history; contextual next steps; readable rule names; parameters behind progressive disclosure; explicit loading/success/error feedback; prevention of overlapping mutations; a cancellable reset; keyboard-managed native dialogs; reduced-motion support; responsive tables; time-slider keyboard controls. Help remains in the same place on every view. The Arabic PDF uses exact English button labels.

Acceptance: complete discovery, seven individual approvals, scheduling, chaos, safe repair, PDF upload and certificate export; inspect all six views and the mobile menu; check focus and browser logs. Render and visually inspect every guide page before delivery.
