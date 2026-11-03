# ADR 01: Project Identity, Lineage, and Licence Compliance

**Date:** 2026-11-03  
**Status:** Accepted  

---

## Context
The footprint project originated as a fork/clone of `Datalux/Osintgram`, an open-source OSINT tool for Instagram. While Osintgram provided general profile and feed inspection tools, footprint's mission is fundamentally different: to build an independent, modular social intelligence platform centered around **Reverse Comment Search** and public interaction analysis.

We need to establish our own project identity while strictly adhering to copyright, licensing, and attribution requirements.

## Decision
1. **Repository Identity**: Rebrand the product as **footprint**. Maintain independent repository governance under `Devanshyadav118/footprint`.
2. **Licence Retention**: The inherited codebase is licensed under the **GNU General Public License v3.0 (GPL-3.0)**. We retain the GPLv3 licence for footprint, ensuring full compatibility, open-source redistribution rights, and copyleft protections.
3. **Attribution & History**: 
   - Preserve the complete inherited Git commit history.
   - Maintain the original repository as the `upstream` Git remote (`https://github.com/Datalux/Osintgram.git`).
   - Retain all existing copyright notices belonging to Giuseppe Criscione (Datalux) and Osintgram contributors.
   - Include clear notices in documentation and modified source files detailing modifications and dates.
4. **No Destructive Overwriting**: New components and modular packages will be created alongside the working baseline rather than blindly deleting or renaming files.

## Consequences
- Full legal compliance with GPLv3.
- Upstream improvements or bug fixes from Osintgram can still be inspected and selectively merged via the `upstream` remote.
- Clear lineage and transparent attribution for anyone auditing or using the repository.
