# Supply Chain Management App (Django)

An academic demonstration web app for construction-sector supply chain management.

**Key features (assessment-aligned):**

* Sophisticated relational data model: Councils → Projects → Requirements → Bids
* Contractors provide many Service Types (ManyToMany)
* One overall Management Company is required per project (explicit model)
* Clean URLs:
  * `/projects/`
  * `/projects/<slug>/`
  * `/contractors/<id>/`
* Read-only public site; CRUD is handled via Django Admin
* Bootstrap 5 UI with template inheritance
* Admin customisation (list display, search, filters, inlines)


## Run locally

From the repository root:

```bash
cd "Django Project"
pip install -r ../requirements.txt
python manage.py migrate
python manage.py seed_demo_data --clear
python manage.py runserver
```

Then open:

* Public UI: http://localhost:8000/
* Admin CRUD: http://localhost:8000/admin/


## Pages

* **Dashboard:** `/`
* **Projects:** `/projects/` (search & filtering)
* **Project detail:** `/projects/<slug>/` (requirements + bids)
* **Contractors:** `/contractors/` (filter by service type)
* **Contractor detail:** `/contractors/<id>/` (bids + reviews)
* **Councils:** `/councils/` and `/councils/<slug>/`


## Demo data

`seed_demo_data` is a custom management command that inserts realistic placeholder data (councils, projects, contractors, bids and reviews) for marking and screenshots.

```bash
python manage.py seed_demo_data --clear
```


## Admin

The Admin interface is customised to demonstrate professional admin UX:

* `list_display`, `search_fields`, `list_filter`
* Inlines for Project Requirements and Bids
