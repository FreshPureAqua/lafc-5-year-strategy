# LAFC Associate, Business & Data Strategy — Project brief

**Source:** Interview assignment email (Mike Manella). **Due:** 5:00 PM PST Friday, April 24, 2026 (per email).

## Assignment summary

Present a hypothetical **5-year business plan (2026–2030)** to the Club President using the **sample fan/guest experience dataset** (post–global pandemic period 2021–2025 framing in the prompt). Deliverables requested:

- Comprehensive business plan  
- Analysis of the dataset  
- Clear recommendations for club and stadium businesses  
- Context on focus areas and rationale  
- Additional insights from **outside** the provided dataset  
- Explanation of **tools used** and why  
- **Short video (≤10 minutes)** walking through deliverables, insights, and decision-making  

## Interview email (verbatim context)

> We received your application for our Associate, Business & Data Strategy position and would love to include you as part of our interview process!  
> As the first initial step, we are asking you to complete a short fictional project that mirrors the type of work involved in the role. The goal is to understand how you think through data preparation, visualize insights, utilize software or tools for your analysis, and present your ideas coherently.  
> For this project, you’ll be tasked with presenting a hypothetical business plan to our Club President on the future of the club. It has been 5 years since the global pandemic (2021-2025), and we would like you to utilize the associated sample dataset (attached, crafted specifically for this project) to learn more about what our fans and guests feel about their experience at events with LAFC and BMO Stadium. Using this information, please showcase your plan for success over the next 5 years (2026-2030) and walk our Club President through your thinking, as if you owned the execution of your business plan end-to-end.  
> … (tooling examples: Sigma, Sheets, Excel, Looker, Tableau, Power BI, Mode, Python, R; Figma, Canva, Docs, Slides, Notion; Loom/Zoom/Meet, etc.)  
> — Mike Manella

## MVP analysis pipeline — main working prompt (incremental build)

**Goal:** Turn open-text fan survey feedback into clear business themes, then analyze which issues matter most by **spend level**, **membership status**, and **seating location**.

### Constraints

- Build **step by step**; after each stage, **stop**, show code output, and explain before continuing.  
- Keep code **beginner-readable**.  
- Save **intermediate outputs to CSV** for inspection.  
- Do **not** jump to advanced NLP first; start with **rule-based keyword tagging**.

### Stages

1. Load and inspect the Excel file  
2. Clean core fields: dates, spend, member flag, seating location, feedback text  
3. Create segmentation variables (e.g. `spend_segment`, `response_lag_days`)  
4. Rule-based feedback tagging: parking, food, staff, entry/lines, seating/access, rideshare, restrooms, ticketing/app/communication, atmosphere/audio, pricing/value, merchandise, accessibility, other  
5. Manual validation sample of tagged comments  
6. Summary tables overall and by member status, seating location, spend segment  
7. Simple charts  
8. Short business insights summary  

### Technical preferences

- **Python** + **pandas**  
- **Modular functions**  
- Save outputs after each stage  
- Be explicit about **assumptions**  
- Make category **keywords easy to edit**

### Starting point for the assistant

**Stage 1 only first:** load the file; inspect columns, dtypes, missing values, and sample rows.

---

*This file is the canonical project + pipeline spec for this workspace. Update it if the brief or stages change.*
