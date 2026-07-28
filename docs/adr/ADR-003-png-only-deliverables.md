# ADR-003: PNG-Only Architecture Deliverables

## Status
Accepted

## Date
2026-07-25

## Context
Architecture diagrams must be delivered as high-resolution PNG (min 300 DPI, 1920x1080+) as final artifacts. Source formats (.drawio, Mermaid, PlantUML) are working documents only.

## Decision
- Final architecture deliverables: High-res PNG only (300 DPI minimum)
- Source formats (.drawio, Mermaid, PlantUML) retained as working documents in repo
- PNG export automated via drawio-export CLI where possible
- Known limitation: drawio-export has XML parsing issues with current .drawio files - manual export required

## Consequences
- Stakeholders receive consistent, high-quality visual artifacts
- Source formats remain editable for future changes
- Export process documented as known issue for future automation

## Alternatives Considered
- Mermaid source as deliverable: Rejected - rendering inconsistencies across viewers
- PlantUML source: Rejected - requires Java runtime
- .drawio source: Rejected - requires draw.io application
- SVG: Rejected - rasterization issues at high DPI

## Related
- PLAN.md: M3 demo command (PNG deliverables)
- docs/architecture/*.drawio: Source files