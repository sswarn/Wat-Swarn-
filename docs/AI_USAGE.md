# AI Usage Disclosure (Academic Integrity)

This project used an AI assistant as a *development aid* (similar to an advanced autocomplete / pair-programming tool). The final implementation was **reviewed, edited and tested** by the student.

## Where AI was used

The AI assistant was used in the following areas:

1. **Domain modelling & relationships**
   * Brainstormed and refined an entity-relationship model suitable for construction supply chains (Council, Project, ServiceType, Contractor, ManagementCompany, Bid, etc.).
   * Proposed relational patterns such as:
     * Many-to-many between Contractor and ServiceType
     * Many-to-many between Project and ServiceType using a through model to capture requirement metadata.

2. **Boilerplate Django code**
   * Drafted initial versions of `models.py`, `admin.py`, `views.py` (class-based views) and `urls.py`.
   * Suggested best-practice constraints (e.g., check constraints for bid type integrity).

3. **UI scaffolding (Bootstrap + templates)**
   * Generated initial HTML structure for templates, including:
     * `base.html` layout with navigation
     * list and detail pages for projects, contractors and councils
   * Suggested Bootstrap components for a consistent professional interface.

4. **Demo/seed data**
   * Proposed a realistic dataset and created a management command (`seed_demo_data`) that inserts placeholder records for marking and screenshots.

## How AI was *not* used

* AI did **not** run code or deploy anything.
* AI did **not** provide private data, credentials, or third-party proprietary code.
* The final implementation decisions (validation, constraints, naming, content, and testing) were made by the student.

## Verification performed by the student

To ensure correctness and academic quality:

* Ran `python manage.py check` and fixed any reported issues.
* Generated and applied migrations.
* Seeded the database using `python manage.py seed_demo_data --clear`.
* Manually reviewed templates for semantic structure and accessibility.

## Example prompts (summary)

Examples of prompts used during development (paraphrased):

* "Design a relational Django model for construction project supply chain bidding."
* "Create admin customisations with list_display, filters, search, and inlines."
* "Generate Bootstrap templates using base.html inheritance for project list/detail."
* "Provide a management command to seed realistic demo data."

---

**Note to marker:** This disclosure is intended to support transparency and academic integrity.
