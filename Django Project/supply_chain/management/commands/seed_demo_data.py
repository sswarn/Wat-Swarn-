"""Seed the database with realistic demo data.

This supports the assessment requirement to include sample/placeholder data.
All data entry remains admin-only in production; this command is purely for
local demos and marking.

Usage:
  python manage.py seed_demo_data
  python manage.py seed_demo_data --clear
"""

from __future__ import annotations

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from supply_chain.models import (
    Bid,
    Contractor,
    ContractorReview,
    Council,
    ManagementCompany,
    Project,
    ProjectServiceRequirement,
    ServiceType,
)


class Command(BaseCommand):
    help = "Seed the database with demo construction supply-chain data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing SCM data before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["clear"]:
            self.stdout.write(self.style.WARNING("Clearing existing data…"))
            Bid.objects.all().delete()
            ContractorReview.objects.all().delete()
            ProjectServiceRequirement.objects.all().delete()
            Project.objects.all().delete()
            Contractor.objects.all().delete()
            ManagementCompany.objects.all().delete()
            ServiceType.objects.all().delete()
            Council.objects.all().delete()

        # --- Councils ---
        councils = {
            "Leeds": {
                "contact": "Sarah Hughes",
                "contact_email": "sarah.hughes@leeds.gov.uk",
            },
            "Manchester": {
                "contact": "Ibrahim Khan",
                "contact_email": "ibrahim.khan@manchester.gov.uk",
            },
            "Birmingham": {
                "contact": "Priya Patel",
                "contact_email": "priya.patel@birmingham.gov.uk",
            },
        }

        council_objs: dict[str, Council] = {}
        for name, fields in councils.items():
            obj, _ = Council.objects.get_or_create(
                name=name,
                defaults={
                    **fields,
                    "slug": slugify(name),
                },
            )
            council_objs[name] = obj

        # --- Service types ---
        service_names = [
            ("Excavation", "Groundworks, trenching and bulk earth movement."),
            ("Traffic Management", "Temporary traffic control, cones, signage, permits."),
            ("Road Surfacing", "Tarmac/asphalt laying, compacting and finishing."),
            ("Line Painting", "Road markings, thermoplastic, reflective paint."),
            ("Site Facilities", "Toilets, catering, welfare units, waste handling."),
            ("Concrete Supply", "Ready-mix concrete supply and scheduling."),
        ]

        service_objs: dict[str, ServiceType] = {}
        for name, desc in service_names:
            st, _ = ServiceType.objects.get_or_create(
                name=name,
                defaults={
                    "slug": slugify(name),
                    "description": desc,
                },
            )
            service_objs[name] = st

        # --- Contractors ---
        contractors = [
            {
                "name": "North Excavation Ltd",
                "location": "Leeds",
                "email": "ops@northexcavation.co.uk",
                "service_types": ["Excavation"],
            },
            {
                "name": "SafeFlow Traffic Management",
                "location": "Manchester",
                "email": "bids@safeflow-tm.co.uk",
                "service_types": ["Traffic Management"],
            },
            {
                "name": "Yorkshire Surfacing Co",
                "location": "Leeds",
                "email": "tenders@yorks-surfacing.co.uk",
                "service_types": ["Road Surfacing", "Line Painting"],
            },
            {
                "name": "LinePro Markings",
                "location": "Bradford",
                "email": "hello@linepro.co.uk",
                "service_types": ["Line Painting"],
            },
            {
                "name": "SiteServe Facilities",
                "location": "Birmingham",
                "email": "sales@siteserve.co.uk",
                "service_types": ["Site Facilities"],
            },
            {
                "name": "ConcreteWorks UK",
                "location": "Birmingham",
                "email": "dispatch@concreteworks.uk",
                "service_types": ["Concrete Supply"],
            },
        ]

        contractor_objs: dict[str, Contractor] = {}
        for c in contractors:
            obj, _ = Contractor.objects.get_or_create(
                name=c["name"],
                defaults={
                    "location": c.get("location", ""),
                    "email": c.get("email", ""),
                },
            )
            obj.service_types.set([service_objs[name] for name in c["service_types"]])
            contractor_objs[c["name"]] = obj

        # --- Management companies (mandatory on projects) ---
        mgmt_companies = [
            {
                "name": "BuildManage Group",
                "headquarters": "London",
                "email": "tenders@buildmanage.group",
            },
            {
                "name": "Civic Project Management Ltd",
                "headquarters": "Leeds",
                "email": "bids@civicpm.co.uk",
            },
            {
                "name": "Northern Infrastructure PM",
                "headquarters": "Manchester",
                "email": "hello@northernipm.co.uk",
            },
        ]

        mgmt_objs: dict[str, ManagementCompany] = {}
        for m in mgmt_companies:
            obj, _ = ManagementCompany.objects.get_or_create(
                name=m["name"],
                defaults={
                    "headquarters": m.get("headquarters", ""),
                    "email": m.get("email", ""),
                },
            )
            mgmt_objs[m["name"]] = obj

        # --- Projects ---
        projects = [
            {
                "title": "Roundabout Modification in North Leeds",
                "location": "North Leeds",
                "council": "Leeds",
                "status": Project.Status.PLANNED,
                "budget": Decimal("2500000.00"),
                "requirements": [
                    ("Excavation", 2, "Night works where feasible."),
                    ("Traffic Management", 1, "Lane closures with clear diversion signage."),
                    ("Road Surfacing", 1, "Asphalt wearing course incl. compaction reports."),
                    ("Line Painting", 1, "Thermoplastic, reflective beads."),
                    ("Site Facilities", 1, "Toilets and welfare unit on site."),
                ],
                "selected_management": "Civic Project Management Ltd",
            },
            {
                "title": "Motorway Upgrade: M60 Junction 12",
                "location": "M60 J12",
                "council": "Manchester",
                "status": Project.Status.ACTIVE,
                "budget": Decimal("12000000.00"),
                "requirements": [
                    ("Excavation", 3, "Cut/fill and drainage trenching."),
                    ("Traffic Management", 2, "Night-time closures; permit coordination."),
                    ("Road Surfacing", 2, "Binder and wearing course."),
                    ("Concrete Supply", 1, "Barrier bases and foundation pours."),
                    ("Site Facilities", 1, "Welfare unit and catering."),
                ],
                "selected_management": "Northern Infrastructure PM",
            },
            {
                "title": "New Community Health Centre (South Birmingham)",
                "location": "South Birmingham",
                "council": "Birmingham",
                "status": Project.Status.PLANNED,
                "budget": Decimal("8500000.00"),
                "requirements": [
                    ("Excavation", 2, "Bulk dig and spoil removal."),
                    ("Concrete Supply", 2, "Slab and foundations schedule."),
                    ("Site Facilities", 1, "Toilets, welfare, waste collections."),
                    ("Traffic Management", 1, "Pedestrian routing around site."),
                ],
                "selected_management": "BuildManage Group",
            },
        ]

        project_objs: dict[str, Project] = {}
        for p in projects:
            obj, _ = Project.objects.get_or_create(
                slug=slugify(p["title"]),
                defaults={
                    "title": p["title"],
                    "description": (
                        "This is a representative demo project description. "
                        "In a production system this would include technical drawings, "
                        "phasing constraints and procurement documentation."
                    ),
                    "location": p["location"],
                    "budget_gbp": p["budget"],
                    "status": p["status"],
                    "council": council_objs[p["council"]],
                    "management_company_required": True,
                    "selected_management_company": mgmt_objs[p["selected_management"]],
                },
            )

            # Upsert requirements
            for service_name, qty, notes in p["requirements"]:
                ProjectServiceRequirement.objects.get_or_create(
                    project=obj,
                    service_type=service_objs[service_name],
                    defaults={
                        "contractors_needed": qty,
                        "notes": notes,
                    },
                )

            project_objs[p["title"]] = obj

        # --- Bids ---
        def service_bid(project: Project, contractor_name: str, service: str, amount: str, status: str):
            Bid.objects.get_or_create(
                project=project,
                bid_type=Bid.BidType.SERVICE,
                contractor=contractor_objs[contractor_name],
                service_type=service_objs[service],
                defaults={
                    "amount_gbp": Decimal(amount),
                    "status": status,
                    "message": "Pricing includes labour, plant and standard materials.",
                },
            )

        def management_bid(project: Project, company_name: str, amount: str, status: str):
            Bid.objects.get_or_create(
                project=project,
                bid_type=Bid.BidType.MANAGEMENT,
                management_company=mgmt_objs[company_name],
                defaults={
                    "amount_gbp": Decimal(amount),
                    "status": status,
                    "message": "Includes reporting cadence, stakeholder management and H&S oversight.",
                },
            )

        p1 = project_objs["Roundabout Modification in North Leeds"]
        service_bid(p1, "North Excavation Ltd", "Excavation", "520000.00", Bid.Status.PENDING)
        service_bid(p1, "SafeFlow Traffic Management", "Traffic Management", "155000.00", Bid.Status.APPROVED)
        service_bid(p1, "Yorkshire Surfacing Co", "Road Surfacing", "910000.00", Bid.Status.PENDING)
        service_bid(p1, "LinePro Markings", "Line Painting", "82000.00", Bid.Status.PENDING)
        service_bid(p1, "SiteServe Facilities", "Site Facilities", "42000.00", Bid.Status.APPROVED)
        management_bid(p1, "BuildManage Group", "130000.00", Bid.Status.PENDING)
        management_bid(p1, "Civic Project Management Ltd", "115000.00", Bid.Status.APPROVED)

        p2 = project_objs["Motorway Upgrade: M60 Junction 12"]
        service_bid(p2, "North Excavation Ltd", "Excavation", "1750000.00", Bid.Status.PENDING)
        service_bid(p2, "SafeFlow Traffic Management", "Traffic Management", "420000.00", Bid.Status.PENDING)
        service_bid(p2, "Yorkshire Surfacing Co", "Road Surfacing", "3200000.00", Bid.Status.PENDING)
        service_bid(p2, "ConcreteWorks UK", "Concrete Supply", "590000.00", Bid.Status.PENDING)
        service_bid(p2, "SiteServe Facilities", "Site Facilities", "68000.00", Bid.Status.PENDING)
        management_bid(p2, "Northern Infrastructure PM", "240000.00", Bid.Status.APPROVED)

        p3 = project_objs["New Community Health Centre (South Birmingham)"]
        service_bid(p3, "North Excavation Ltd", "Excavation", "840000.00", Bid.Status.PENDING)
        service_bid(p3, "ConcreteWorks UK", "Concrete Supply", "1200000.00", Bid.Status.PENDING)
        service_bid(p3, "SiteServe Facilities", "Site Facilities", "51000.00", Bid.Status.PENDING)
        service_bid(p3, "SafeFlow Traffic Management", "Traffic Management", "98000.00", Bid.Status.PENDING)
        management_bid(p3, "BuildManage Group", "190000.00", Bid.Status.PENDING)

        # --- Reviews ---
        ContractorReview.objects.get_or_create(
            contractor=contractor_objs["SafeFlow Traffic Management"],
            project=p1,
            defaults={
                "reviewer_name": "Leeds Council Procurement",
                "rating": 5,
                "comment": "Excellent compliance documentation and smooth night closures.",
            },
        )

        ContractorReview.objects.get_or_create(
            contractor=contractor_objs["Yorkshire Surfacing Co"],
            project=p2,
            defaults={
                "reviewer_name": "Manchester Council",
                "rating": 4,
                "comment": "Strong delivery and QA reporting; minor schedule slippage recovered quickly.",
            },
        )

        ContractorReview.objects.get_or_create(
            contractor=contractor_objs["SiteServe Facilities"],
            project=p3,
            defaults={
                "reviewer_name": "Birmingham Council",
                "rating": 4,
                "comment": "Reliable site welfare support and rapid response to issues.",
            },
        )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))