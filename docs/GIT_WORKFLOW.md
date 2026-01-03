# Git Workflow & Commit Strategy

This project demonstrates a professional, assessment-aligned Git workflow. The approach mirrors a simplified **GitHub Flow**:

* `main` branch stays runnable.
* Work is completed in small logical steps.
* Each stage ends with a **checkpoint commit**.
* Commits have clear intent and are easy to review.

## Development stages and checkpoint commits

Below is an example sequence of commits that maps directly onto the marking rubric.

### 1) Project setup

* `chore: initialise Django project and supply_chain app`
* `chore: add requirements and basic README`

### 2) Model design

* `feat(models): implement core domain model (Council, Project, ServiceType, Contractor, ManagementCompany, Bid)`
* `feat(models): add constraints and through model for project requirements`
* `chore: create and apply initial migrations`

### 3) Admin configuration

* `feat(admin): register models and add list_display/search/filters`
* `feat(admin): add inlines for requirements and bids`

### 4) Views and URL routing

* `feat(views): add dashboard and read-only list/detail views`
* `feat(urls): implement clean URLs (/projects/, /contractors/, /councils/)`

### 5) Templates and styling

* `feat(templates): add base.html and Bootstrap layout`
* `feat(templates): add project list/detail pages`
* `feat(templates): add contractor and council pages`
* `style: add minimal custom CSS on top of Bootstrap`

### 6) Extensions

* `feat: add project status tracking and bid approval indicator`
* `feat: add contractor review/rating system`
* `feat: add search and filtering for projects and contractors`
* `feat: add dashboard summary statistics`

### 7) Demo data and documentation

* `feat: add seed_demo_data management command`
* `docs: document AI usage and git workflow`

## Commit message guidelines

This project uses conventional-style prefixes to make history easy to scan:

* `feat:` new functionality
* `fix:` bug fix
* `docs:` documentation only
* `style:` formatting / CSS changes
* `chore:` tooling, configuration, or non-feature tasks

## Example checkpoint granularity

Avoid "mega-commits". Each checkpoint should be reviewable:

* 1–3 files per commit for small changes.
* A single feature area per commit (e.g., "admin customisation" or "project list view").
* Run `python manage.py check` (and ideally `migrate`) before checkpoint commits.

---

**Note:** The specific messages above are examples; the key marking requirement is clarity and traceability.
