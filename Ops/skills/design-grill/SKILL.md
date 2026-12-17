---
name: design-grill
description: Interrogate a creative or UI design across visual hierarchy, aesthetic register, density, typography, color, edge states, motion, and target-renderer limits — one sharp decision at a time — before wireframing or coding.
---

# Design Grill

## Purpose

Turn a rough visual, dashboard, web or app idea into a sharp, buildable creative brief through an adversarial design interview. Use this before wireframing, design-system setup or UI implementation whenever the aesthetic, layout, information density or interaction feel is not yet locked.

## Inputs

Start with the owner's concept, target product and any visual examples or dislikes. Before asking the first question:
- Inspect the target product's `BRIEF.md`, `DESIGN.md`, manifest or UI code (if it exists) so every proposal respects what the target can actually render (browser, webview, native desktop, TV, mobile).
- Check any existing local font, token or design reference files referenced by the owning workspace read-only when helpful.

## Workflow

Walk the seven design axes below **one decision branch at a time**. For each question, propose a concrete recommended direction, contrast it against a sharp alternative using **one real piece of content from this product**, and name the visual or engineering tradeoff. Skip any axis already settled by existing evidence.

1. **Primary Job & Glance Hierarchy.** Pin down what must read in 2 seconds (ambient glance), 20 seconds (active scan) and on-demand drill-down. Force an explicit cut list for what gets hidden or dropped first when space is tight.
2. **Aesthetic Register & Anti-References.** Never accept vague adjectives ("clean", "tactical", "modern", "minimal") at face value. Show how two concrete treatments render the same real widget or header, and require at least two explicit **anti-references** (looks, clichés or patterns this design must never resemble).
3. **Layout Geometry & Information Density.** Lock the grid cadence, panel hierarchy, viewport targets (ultrawide, 16:9, split-screen, narrow/mobile), chrome budget and density posture. If the owner asks for both high density and generous breathing room, expose the collision and resolve which wins where.
4. **Typography, Color & Surface Material.** Resolve font roles (display, UI, tabular/monospace numerals), semantic color tokens (canvas, elevated surface, hairline, accent, nominal/warn/critical) and surface treatment (flat matte, hairline grid, subtle grain, blur/glass — gated by actual target-renderer support).
5. **Data, Components & Edge States.** Interrogate how real data behaves: chart/component choices, live refresh cadence, high/low-cardinality spikes and every non-happy state (loading, empty, stale/disconnected, alert storm, error, keyboard focus).
6. **Motion & Interactive Feedback.** Set the motion budget (none/instant, clinical micro-feedback or expressive transitions), live-update restraint (no distracting jitter) and `prefers-reduced-motion` fallback.
7. **Deliverable & Handoff Target.** Confirm the immediate next artifact: a style guide or wireframe in the owner's design tool, a standalone creative brief or a product `DESIGN.md` handoff.

Do not create design files, install packages or edit application code during the interview.

## Outputs

Deliver a **Locked Creative Brief** in chat (or at an owner-named path on request):
- **Visual Direction & Core Metaphor:** concrete, paste-ready art-direction summary plus explicit **Anti-References**.
- **Glance Hierarchy & Layout Geometry:** 2s / 20s / drill-down tiers, viewport breakpoints and density rules.
- **Type, Color & Material System:** named font roles, semantic palette rules and renderer-verified surface treatments.
- **Component & Edge-State Matrix:** key widgets plus loading, empty, stale, alert and keyboard-focus rules.
- **Motion Budget:** allowed transitions, live-update restraint and reduced-motion behavior.
- **Sourced Leads & Constraints:** local reference links, font choices and target-renderer limits.
- **Next Action & Acceptance Check:** exact handoff step and how to judge the first pass.
