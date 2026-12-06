"""
Database seed script for the Creative Marketing Agency Platform.
This script seeds the database with initial data if tables are empty.
It is called automatically on application startup.
"""

import logging
from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.passwords import hash_password

logger = logging.getLogger(__name__)


def parse_date(date_str: str) -> date:
    """Parse a date string (YYYY-MM-DD) to a Python date object."""
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def parse_datetime(dt_str: str) -> datetime:
    """Parse a datetime string (ISO format) to a Python datetime object (naive, without timezone)."""
    dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    # Return naive datetime (without timezone) for PostgreSQL timestamp without time zone columns
    return dt.replace(tzinfo=None)


# =============================================================================
# SEED DATA - All data organized by table
# =============================================================================

# Users data
USERS_DATA = [
    (
        "usr_001",
        "owner@agency.com",
        "123456",
        "Rajesh Menon",
        "agency_owner",
        48,
        None,
        None,
    ),
    (
        "usr_002",
        "ops@agency.com",
        "123456",
        "Ananya Gupta",
        "ops_admin",
        48,
        None,
        None,
    ),
    (
        "usr_003",
        "pm@agency.com",
        "123456",
        "Vikram Patel",
        "project_manager",
        48,
        None,
        None,
    ),
    (
        "usr_004",
        "pm2@agency.com",
        "123456",
        "Priya Nair",
        "project_manager",
        48,
        None,
        None,
    ),
    (
        "usr_005",
        "team@agency.com",
        "123456",
        "Arjun Reddy",
        "team_member",
        48,
        "Designer",
        None,
    ),
    (
        "usr_006",
        "dev@agency.com",
        "123456",
        "Karthik Iyer",
        "team_member",
        48,
        "Developer",
        None,
    ),
    (
        "usr_007",
        "copy@agency.com",
        "123456",
        "Neha Sharma",
        "team_member",
        48,
        "Copywriter",
        None,
    ),
    (
        "usr_008",
        "anim@agency.com",
        "123456",
        "Sneha Joshi",
        "team_member",
        48,
        "Animator",
        None,
    ),
    (
        "usr_009",
        "client@agency.com",
        "123456",
        "Rohan Kapoor",
        "client",
        48,
        None,
        None,
    ),
    (
        "usr_010",
        "client2@agency.com",
        "123456",
        "Meera Desai",
        "client",
        48,
        None,
        None,
    ),
    (
        "usr_011",
        "riya@agency.com",
        "123456",
        "Riya Malhotra",
        "team_member",
        48,
        "Designer",
        None,
    ),
    (
        "usr_012",
        "vikram.s@agency.com",
        "123456",
        "Vikram Singh",
        "team_member",
        48,
        "Developer",
        None,
    ),
    (
        "usr_013",
        "amit@agency.com",
        "123456",
        "Amit Joshi",
        "team_member",
        48,
        "Animator",
        None,
    ),
    (
        "usr_014",
        "isha@agency.com",
        "123456",
        "Ishaan Verma",
        "team_member",
        48,
        "QA Analyst",
        None,
    ),
    (
        "usr_015",
        "deepa@agency.com",
        "123456",
        "Deepa Krishnan",
        "team_member",
        48,
        "Content Strategist",
        None,
    ),
    (
        "usr_016",
        "rohan.t@agency.com",
        "123456",
        "Rohan Thakur",
        "team_member",
        48,
        "Frontend Developer",
        None,
    ),
    ("usr_017", "client3@agency.com", "123456", "Kavita Rao", "client", 48, None, None),
]

# Clients data
CLIENTS_DATA = [
    (
        "cli_001",
        "usr_009",
        "NovaTech Solutions",
        "Technology",
        "Rohan Kapoor",
        "rohan@novatech.in",
        "+91 98765 43210",
        "100 Innovation Drive, HSR Layout, Bengaluru, Karnataka 560102",
        "active",
        "2024-03-15",
    ),
    (
        "cli_002",
        "usr_010",
        "Lumière Fashion",
        "Fashion & Retail",
        "Meera Desai",
        "meera@lumierefashion.in",
        "+91 98765 43211",
        "450 Linking Road, Bandra West, Mumbai, Maharashtra 400050",
        "active",
        "2024-06-01",
    ),
    (
        "cli_003",
        "usr_017",
        "FoodieApp Inc.",
        "Food & Beverage",
        "Vikram Bhatia",
        "vikram@foodieapp.in",
        "+91 98765 43212",
        "22 Connaught Place, New Delhi, Delhi 110001",
        "active",
        "2024-09-10",
    ),
    (
        "cli_004",
        None,
        "FitPulse Health",
        "Health & Fitness",
        "Aisha Khan",
        "aisha@fitpulse.co.in",
        "+91 98765 43213",
        "78 Banjara Hills, Hyderabad, Telangana 500034",
        "active",
        "2026-01-05",
    ),
]

# Projects data
PROJECTS_DATA = [
    (
        "prj_001",
        "NovaTech Dashboard Redesign",
        "Complete overhaul of the analytics dashboard UI/UX. Includes new data visualization components, responsive redesign, accessibility improvements, and a modern design system implementation.",
        "cli_001",
        "usr_003",
        "in_progress",
        "high",
        "2026-01-15",
        "2026-03-20",
        2800000.00,
        "INR",
        ["dashboard", "ux-redesign", "data-viz", "responsive"],
        "2026-01-10",
        "2026-03-10",
    ),
    (
        "prj_002",
        "Lumière Spring Campaign",
        "Brand campaign for Lumière Fashion's Spring/Summer collection. Includes brand strategy, video production, photography, social media assets, and launch materials across digital channels.",
        "cli_002",
        "usr_004",
        "review",
        "urgent",
        "2026-02-01",
        "2026-04-10",
        4500000.00,
        "INR",
        ["brand-campaign", "video", "photography", "social-media"],
        "2026-01-20",
        "2026-03-12",
    ),
    (
        "prj_003",
        "FoodieApp Mobile Design",
        "End-to-end mobile app UI design for the FoodieApp iOS and Android platforms. Includes user research, wireframing, UI design, and a comprehensive design system.",
        "cli_003",
        "usr_003",
        "in_progress",
        "medium",
        "2026-01-20",
        "2026-03-13",
        1800000.00,
        "INR",
        ["mobile", "app-design", "ui", "design-system"],
        "2026-01-15",
        "2026-03-08",
    ),
    (
        "prj_004",
        "FitPulse App Launch",
        "Full product design and launch campaign for the FitPulse fitness tracking app. Includes product design, marketing site, launch assets, and ongoing optimization.",
        "cli_004",
        "usr_004",
        "planning",
        "high",
        "2026-03-15",
        "2026-05-08",
        3500000.00,
        "INR",
        ["product-design", "app", "launch-campaign", "health"],
        "2026-03-01",
        "2026-03-12",
    ),
]

# Project team members data (junction table)
PROJECT_TEAM_MEMBERS_DATA = [
    ("prj_001", "usr_005"),
    ("prj_001", "usr_006"),
    ("prj_001", "usr_007"),
    ("prj_001", "usr_011"),
    ("prj_001", "usr_014"),
    ("prj_001", "usr_016"),
    ("prj_002", "usr_005"),
    ("prj_002", "usr_007"),
    ("prj_002", "usr_008"),
    ("prj_002", "usr_011"),
    ("prj_002", "usr_013"),
    ("prj_002", "usr_015"),
    ("prj_003", "usr_005"),
    ("prj_003", "usr_006"),
    ("prj_003", "usr_011"),
    ("prj_003", "usr_014"),
    ("prj_003", "usr_016"),
    ("prj_004", "usr_005"),
    ("prj_004", "usr_006"),
    ("prj_004", "usr_007"),
    ("prj_004", "usr_008"),
    ("prj_004", "usr_011"),
    ("prj_004", "usr_013"),
    ("prj_004", "usr_015"),
    ("prj_004", "usr_016"),
]

# Milestones data
MILESTONES_DATA = [
    (
        "ms_001",
        "prj_001",
        "Discovery & Research",
        "User research, competitor analysis, stakeholder interviews, and requirements gathering.",
        "2026-01-28",
        "completed",
        1,
    ),
    (
        "ms_002",
        "prj_001",
        "Design & Prototyping",
        "Wireframes, high-fidelity mockups, interactive prototype, and stakeholder review.",
        "2026-02-14",
        "completed",
        2,
    ),
    (
        "ms_003",
        "prj_001",
        "Development & QA",
        "Front-end implementation, component library, responsive build, and quality assurance.",
        "2026-03-06",
        "pending",
        3,
    ),
    (
        "ms_004",
        "prj_001",
        "Final Delivery",
        "Design handoff, documentation, training, and project wrap-up.",
        "2026-03-20",
        "pending",
        4,
    ),
    (
        "ms_005",
        "prj_002",
        "Brand Discovery",
        "Brand audit, audience research, and creative strategy development.",
        "2026-02-14",
        "completed",
        1,
    ),
    (
        "ms_006",
        "prj_002",
        "Concept Development",
        "Campaign concept, mood boards, visual direction, and creative brief finalization.",
        "2026-02-28",
        "completed",
        2,
    ),
    (
        "ms_007",
        "prj_002",
        "Production",
        "Video production, photography, and asset creation across all campaign touchpoints.",
        "2026-03-21",
        "in_progress",
        3,
    ),
    (
        "ms_008",
        "prj_002",
        "Campaign Launch",
        "Final assets, media placement, social launch, and performance tracking setup.",
        "2026-04-10",
        "pending",
        4,
    ),
    (
        "ms_009",
        "prj_003",
        "Research & Strategy",
        "User research, competitive analysis, and product strategy workshops.",
        "2026-01-31",
        "completed",
        1,
    ),
    (
        "ms_010",
        "prj_003",
        "Wireframing",
        "Information architecture, user flows, and low-fidelity wireframes for all screens.",
        "2026-02-11",
        "completed",
        2,
    ),
    (
        "ms_011",
        "prj_003",
        "UI Design",
        "High-fidelity mockups, component design, and visual design system.",
        "2026-02-28",
        "completed",
        3,
    ),
    (
        "ms_012",
        "prj_003",
        "Handoff & Delivery",
        "Developer handoff, asset export, documentation, and QA.",
        "2026-03-13",
        "pending",
        4,
    ),
    (
        "ms_013",
        "prj_004",
        "Concept & Strategy",
        "Product concept development, market research, and go-to-market strategy.",
        "2026-03-27",
        "pending",
        1,
    ),
    (
        "ms_014",
        "prj_004",
        "Product Design",
        "UX design, UI design, and interactive prototype for the core app experience.",
        "2026-04-10",
        "pending",
        2,
    ),
    (
        "ms_015",
        "prj_004",
        "Marketing Assets",
        "Launch campaign assets, website, social media content, and app store materials.",
        "2026-04-24",
        "pending",
        3,
    ),
    (
        "ms_016",
        "prj_004",
        "Launch & Beta",
        "Beta launch, user feedback collection, iteration, and full public launch.",
        "2026-05-01",
        "pending",
        4,
    ),
    (
        "ms_017",
        "prj_004",
        "Post-Launch Optimization",
        "Performance tracking, A/B testing, analytics review, and optimization recommendations.",
        "2026-05-08",
        "pending",
        5,
    ),
]

# Tasks data - Format: (id, project_id, milestone_id, title, description, assigned_to, status, priority, estimated_hours, logged_hours, due_date, tags, completed_at)
TASKS_DATA = [
    (
        "tsk_001",
        "prj_001",
        "ms_001",
        "User Research Interviews",
        "Conduct 8 user interviews with existing dashboard users to identify pain points and improvement areas.",
        "usr_007",
        "done",
        "high",
        12,
        14,
        "2026-01-25",
        ["research", "ux"],
        "2026-01-24T16:00:00Z",
    ),
    (
        "tsk_002",
        "prj_001",
        "ms_001",
        "Competitive Analysis",
        "Analyze 5 competitor analytics dashboards and document feature comparison matrix.",
        "usr_006",
        "done",
        "medium",
        8,
        8,
        "2026-01-28",
        ["research", "strategy"],
        "2026-01-27T17:30:00Z",
    ),
    (
        "tsk_003",
        "prj_001",
        "ms_002",
        "Wireframe Design",
        "Create low-fidelity wireframes for all 12 dashboard screens and navigation flow.",
        "usr_011",
        "done",
        "high",
        14,
        14,
        "2026-02-04",
        ["design", "wireframe"],
        "2026-02-06T15:00:00Z",
    ),
    (
        "tsk_004",
        "prj_001",
        "ms_002",
        "High-Fidelity Mockups",
        "Design pixel-perfect mockups for all dashboard views with data visualization components.",
        "usr_011",
        "in_progress",
        "high",
        14,
        10,
        "2026-02-11",
        ["design", "ui"],
    ),
    (
        "tsk_005",
        "prj_001",
        "ms_002",
        "Design System Setup",
        "Build a comprehensive design system with components, tokens, and documentation in Figma.",
        "usr_005",
        "in_progress",
        "medium",
        12,
        8,
        "2026-02-14",
        ["design-system", "documentation"],
    ),
    (
        "tsk_006",
        "prj_001",
        "ms_003",
        "Front-End Build",
        "Implement dashboard UI components using React and the approved design system.",
        "usr_006",
        "todo",
        "high",
        14,
        0,
        "2026-02-25",
        ["development", "react"],
    ),
    (
        "tsk_007",
        "prj_001",
        "ms_003",
        "Responsive Implementation",
        "Ensure all dashboard views work seamlessly across tablet and mobile breakpoints.",
        "usr_016",
        "todo",
        "medium",
        10,
        0,
        "2026-03-02",
        ["development", "responsive"],
    ),
    (
        "tsk_008",
        "prj_001",
        "ms_004",
        "QA & Bug Fixes",
        "Cross-browser testing, accessibility audit, and final bug fixes before handoff.",
        "usr_014",
        "todo",
        "medium",
        10,
        0,
        "2026-03-16",
        ["qa", "accessibility"],
    ),
    (
        "tsk_009",
        "prj_001",
        "ms_002",
        "Interactive Prototype",
        "Build a clickable prototype with key user flows for stakeholder presentation.",
        "usr_011",
        "in_review",
        "high",
        8,
        6,
        "2026-02-12",
        ["prototype", "ux"],
    ),
    (
        "tsk_010",
        "prj_001",
        "ms_003",
        "API Integration & Data Layer",
        "Connect dashboard components to backend APIs and implement data fetching logic.",
        "usr_006",
        "todo",
        "high",
        12,
        0,
        "2026-03-04",
        ["development", "api"],
    ),
    (
        "tsk_011",
        "prj_002",
        "ms_005",
        "Brand Audit Report",
        "Comprehensive audit of Lumière's current brand positioning, visual identity, and market perception.",
        "usr_015",
        "done",
        "high",
        10,
        10,
        "2026-02-06",
        ["strategy", "brand"],
        "2026-02-05T17:00:00Z",
    ),
    (
        "tsk_012",
        "prj_002",
        "ms_005",
        "Audience Persona Development",
        "Create 4 detailed audience personas based on customer data and market research.",
        "usr_015",
        "done",
        "high",
        8,
        8,
        "2026-02-10",
        ["research", "strategy"],
        "2026-02-12T16:30:00Z",
    ),
    (
        "tsk_013",
        "prj_002",
        "ms_006",
        "Campaign Concept",
        "Develop 3 campaign concepts with mood boards and visual direction for client presentation.",
        "usr_005",
        "done",
        "urgent",
        12,
        12,
        "2026-02-18",
        ["creative", "concept"],
        "2026-02-16T18:00:00Z",
    ),
    (
        "tsk_014",
        "prj_002",
        "ms_006",
        "Campaign Taglines & Copy",
        "Write campaign taglines, headlines, and body copy for all digital touchpoints.",
        "usr_007",
        "done",
        "high",
        10,
        8,
        "2026-02-21",
        ["copywriting", "creative"],
        "2026-02-23T15:00:00Z",
    ),
    (
        "tsk_015",
        "prj_002",
        "ms_007",
        "Hero Video Production",
        "Produce the 60-second hero brand film for the Spring/Summer campaign.",
        "usr_008",
        "in_progress",
        "urgent",
        16,
        8,
        "2026-03-10",
        ["video", "production"],
    ),
    (
        "tsk_016",
        "prj_002",
        "ms_007",
        "Product Photography",
        "Studio and lifestyle photography for 24 products across the Spring/Summer collection.",
        "usr_013",
        "in_progress",
        "high",
        14,
        10,
        "2026-03-14",
        ["photography", "production"],
    ),
    (
        "tsk_017",
        "prj_002",
        "ms_007",
        "Social Media Assets",
        "Design and produce all social media assets for Instagram, TikTok, Facebook, and Pinterest.",
        "usr_011",
        "in_review",
        "high",
        12,
        10,
        "2026-03-18",
        ["social-media", "design"],
    ),
    (
        "tsk_018",
        "prj_002",
        "ms_008",
        "Launch Campaign Assets",
        "Finalize all launch assets including email banners, landing page, and ad creatives.",
        "usr_005",
        "todo",
        "urgent",
        10,
        0,
        "2026-04-01",
        ["launch", "assets"],
    ),
    (
        "tsk_019",
        "prj_002",
        "ms_007",
        "Social Cut Video",
        "Create 15-second and 30-second social cuts from the hero video for paid social.",
        "usr_013",
        "todo",
        "high",
        10,
        0,
        "2026-03-25",
        ["video", "social"],
    ),
    (
        "tsk_020",
        "prj_002",
        "ms_008",
        "Content Calendar & Scheduling",
        "Plan and schedule all campaign content across social channels for the first 2 weeks post-launch.",
        "usr_015",
        "todo",
        "medium",
        8,
        0,
        "2026-04-06",
        ["content", "social-media"],
    ),
    (
        "tsk_021",
        "prj_003",
        "ms_009",
        "User Research Report",
        "Conduct user interviews and surveys with food delivery app users and compile findings.",
        "usr_005",
        "done",
        "high",
        10,
        10,
        "2026-01-26",
        ["research", "ux"],
        "2026-01-25T16:00:00Z",
    ),
    (
        "tsk_022",
        "prj_003",
        "ms_009",
        "Information Architecture",
        "Define app structure, navigation, and user flows for the core ordering experience.",
        "usr_005",
        "done",
        "high",
        6,
        6,
        "2026-01-29",
        ["ux", "ia"],
        "2026-01-30T15:30:00Z",
    ),
    (
        "tsk_023",
        "prj_003",
        "ms_010",
        "Screen Wireframes",
        "Create wireframes for all 18 screens: onboarding, home, search, restaurant, cart, and checkout.",
        "usr_011",
        "done",
        "high",
        14,
        14,
        "2026-02-06",
        ["wireframe", "ux"],
        "2026-02-04T17:00:00Z",
    ),
    (
        "tsk_024",
        "prj_003",
        "ms_010",
        "Prototype Testing",
        "Build interactive wireframe prototype and conduct usability test sessions.",
        "usr_006",
        "done",
        "medium",
        6,
        6,
        "2026-02-09",
        ["prototype", "testing"],
        "2026-02-10T16:00:00Z",
    ),
    (
        "tsk_025",
        "prj_003",
        "ms_011",
        "UI Design - Core Screens",
        "Design high-fidelity mockups for the core flow: home feed, restaurant page, and checkout.",
        "usr_011",
        "in_progress",
        "high",
        14,
        8,
        "2026-02-20",
        ["ui", "design"],
    ),
    (
        "tsk_026",
        "prj_003",
        "ms_011",
        "Design System",
        "Create a reusable component library with design tokens, typography, and iconography.",
        "usr_005",
        "in_progress",
        "medium",
        10,
        4,
        "2026-02-24",
        ["design-system", "components"],
    ),
    (
        "tsk_027",
        "prj_003",
        "ms_012",
        "Developer Handoff",
        "Prepare design specifications, redlines, and asset exports for the development team.",
        "usr_014",
        "todo",
        "high",
        8,
        0,
        "2026-03-06",
        ["handoff", "documentation"],
    ),
    (
        "tsk_028",
        "prj_004",
        "ms_013",
        "Market Research",
        "Research the fitness app market, competitor landscape, and identify differentiation opportunities.",
        "usr_007",
        "todo",
        "high",
        10,
        0,
        "2026-03-21",
        ["research", "strategy"],
    ),
    (
        "tsk_029",
        "prj_004",
        "ms_013",
        "Go-to-Market Strategy",
        "Develop launch strategy, channel plan, and positioning for the FitPulse app.",
        "usr_015",
        "todo",
        "high",
        10,
        0,
        "2026-03-25",
        ["strategy", "marketing"],
    ),
    (
        "tsk_030",
        "prj_004",
        "ms_014",
        "UX Design & User Flows",
        "Design core user flows: onboarding, workout tracking, progress dashboard, and social features.",
        "usr_016",
        "todo",
        "high",
        12,
        0,
        "2026-04-01",
        ["ux", "design"],
    ),
    (
        "tsk_031",
        "prj_004",
        "ms_014",
        "Visual Design",
        "Create high-fidelity mockups and a polished visual design for the complete app experience.",
        "usr_011",
        "todo",
        "high",
        14,
        0,
        "2026-04-07",
        ["ui", "design"],
    ),
    (
        "tsk_032",
        "prj_004",
        "ms_015",
        "Launch Video",
        "Produce the launch video for social media and app store preview.",
        "usr_008",
        "todo",
        "high",
        12,
        0,
        "2026-04-14",
        ["video", "production"],
    ),
    (
        "tsk_033",
        "prj_004",
        "ms_015",
        "Social Media Campaign",
        "Create and schedule launch campaign content across all social platforms.",
        "usr_013",
        "todo",
        "medium",
        10,
        0,
        "2026-04-18",
        ["social-media", "marketing"],
    ),
    (
        "tsk_034",
        "prj_004",
        "ms_016",
        "Beta Testing Coordination",
        "Coordinate beta tester recruitment, feedback collection, and issue triage.",
        "usr_014",
        "todo",
        "medium",
        8,
        0,
        "2026-04-25",
        ["testing", "coordination"],
    ),
    (
        "tsk_035",
        "prj_004",
        "ms_017",
        "Performance Analytics Setup",
        "Set up analytics dashboards and conversion tracking for post-launch optimization.",
        "usr_006",
        "todo",
        "medium",
        6,
        0,
        "2026-05-01",
        ["analytics", "setup"],
    ),
]

# Timesheet entries data
TIMESHEET_ENTRIES_DATA = [
    (
        "tse_001",
        "usr_007",
        "tsk_001",
        "prj_001",
        "2026-02-03",
        4.0,
        "Prepared interview guide and screening criteria",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_002",
        "usr_007",
        "tsk_001",
        "prj_001",
        "2026-02-04",
        6.0,
        "Conducted 3 user interviews",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_003",
        "usr_007",
        "tsk_001",
        "prj_001",
        "2026-02-05",
        4.0,
        "Conducted 2 user interviews and started synthesis",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_004",
        "usr_005",
        "tsk_002",
        "prj_001",
        "2026-02-06",
        5.0,
        "Analyzed 3 competitor dashboards",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_005",
        "usr_005",
        "tsk_002",
        "prj_001",
        "2026-02-07",
        5.0,
        "Completed competitive analysis matrix",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_006",
        "usr_005",
        "tsk_003",
        "prj_001",
        "2026-02-17",
        8.0,
        "Created wireframes for dashboard overview and analytics screens",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_007",
        "usr_005",
        "tsk_003",
        "prj_001",
        "2026-02-18",
        6.0,
        "Created wireframes for settings, reports, and export screens",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_008",
        "usr_005",
        "tsk_003",
        "prj_001",
        "2026-02-19",
        4.0,
        "Refined wireframes based on PM feedback",
        True,
        "approved",
        "usr_003",
        None,
        None,
    ),
    (
        "tse_009",
        "usr_005",
        "tsk_004",
        "prj_001",
        "2026-02-24",
        8.0,
        "High-fidelity mockups for dashboard overview",
        True,
        "submitted",
        None,
        "2026-02-24T17:00:00",
        None,
    ),
    (
        "tse_010",
        "usr_005",
        "tsk_004",
        "prj_001",
        "2026-02-25",
        7.0,
        "High-fidelity mockups for analytics and reports views",
        True,
        "submitted",
        None,
        "2026-02-25T17:00:00",
        None,
    ),
    (
        "tse_011",
        "usr_005",
        "tsk_004",
        "prj_001",
        "2026-02-26",
        5.0,
        "Data visualization component designs",
        True,
        "submitted",
        None,
        "2026-02-26T17:00:00",
        None,
    ),
    (
        "tse_012",
        "usr_007",
        "tsk_010",
        "prj_002",
        "2026-02-03",
        6.0,
        "Lumière brand audit - competitive landscape analysis",
        True,
        "approved",
        "usr_004",
        None,
        None,
    ),
    (
        "tse_013",
        "usr_007",
        "tsk_010",
        "prj_002",
        "2026-02-04",
        6.0,
        "Brand audit report - findings and recommendations",
        True,
        "approved",
        "usr_004",
        None,
        None,
    ),
    (
        "tse_014",
        "usr_005",
        "tsk_012",
        "prj_002",
        "2026-02-24",
        8.0,
        "Developed campaign concepts A and B with mood boards",
        True,
        "approved",
        "usr_004",
        None,
        None,
    ),
    (
        "tse_015",
        "usr_005",
        "tsk_012",
        "prj_002",
        "2026-02-25",
        7.0,
        "Developed campaign concept C and presentation deck",
        True,
        "approved",
        "usr_004",
        None,
        None,
    ),
    (
        "tse_016",
        "usr_008",
        "tsk_014",
        "prj_002",
        "2026-03-17",
        8.0,
        "Pre-production planning and shot lists for hero video",
        True,
        "submitted",
        None,
        "2026-03-17T16:00:00",
        None,
    ),
    (
        "tse_017",
        "usr_008",
        "tsk_014",
        "prj_002",
        "2026-03-18",
        8.0,
        "Day 1 of video shoot - hero brand film",
        True,
        "submitted",
        None,
        "2026-03-18T16:00:00",
        None,
    ),
    (
        "tse_018",
        "usr_008",
        "tsk_015",
        "prj_002",
        "2026-03-20",
        8.0,
        "Studio photography - 12 products, lookbook style",
        True,
        "draft",
        None,
        None,
        None,
    ),
    (
        "tse_019",
        "usr_008",
        "tsk_015",
        "prj_002",
        "2026-03-21",
        8.0,
        "Studio photography - 12 products, lifestyle shots",
        True,
        "draft",
        None,
        None,
        None,
    ),
    (
        "tse_020",
        "usr_005",
        "tsk_022",
        "prj_003",
        "2026-03-03",
        8.0,
        "UI design - home feed and search results screens",
        True,
        "submitted",
        None,
        "2026-03-03T17:00:00",
        None,
    ),
    (
        "tse_021",
        "usr_005",
        "tsk_022",
        "prj_003",
        "2026-03-04",
        6.0,
        "UI design - restaurant detail and menu screens",
        True,
        "submitted",
        None,
        "2026-03-04T17:00:00",
        None,
    ),
    (
        "tse_022",
        "usr_005",
        "tsk_022",
        "prj_003",
        "2026-03-05",
        4.0,
        "UI design - cart and checkout screens",
        True,
        "submitted",
        None,
        "2026-03-05T17:00:00",
        None,
    ),
    (
        "tse_023",
        "usr_005",
        "tsk_023",
        "prj_003",
        "2026-03-06",
        6.0,
        "Design system - typography, colors, spacing tokens",
        False,
        "draft",
        None,
        None,
        None,
    ),
    (
        "tse_024",
        "usr_003",
        "tsk_003",
        "prj_001",
        "2026-02-20",
        2.0,
        "Internal review of wireframes before client presentation",
        False,
        "approved",
        "usr_002",
        None,
        None,
    ),
    (
        "tse_025",
        "usr_004",
        "tsk_012",
        "prj_002",
        "2026-02-26",
        1.5,
        "Internal alignment meeting for campaign concepts",
        False,
        "approved",
        "usr_002",
        None,
        None,
    ),
    (
        "tse_026",
        "usr_006",
        "tsk_002",
        "prj_001",
        "2026-03-10",
        4.0,
        "Updated competitive analysis with new market data",
        True,
        "submitted",
        None,
        "2026-03-10T17:30:00",
        None,
    ),
    (
        "tse_027",
        "usr_011",
        "tsk_004",
        "prj_001",
        "2026-03-12",
        6.0,
        "Interactive prototype refinements and testing",
        True,
        "submitted",
        None,
        "2026-03-12T16:45:00",
        None,
    ),
    (
        "tse_028",
        "usr_007",
        "tsk_014",
        "prj_002",
        "2026-03-19",
        5.0,
        "Social media copy draft for campaign launch",
        True,
        "submitted",
        None,
        "2026-03-19T15:00:00",
        None,
    ),
    (
        "tse_029",
        "usr_003",
        "tsk_003",
        "prj_001",
        "2026-03-14",
        3.0,
        "Client stakeholder meeting - sprint review",
        False,
        "submitted",
        None,
        "2026-03-14T18:00:00",
        None,
    ),
    (
        "tse_030",
        "usr_004",
        "tsk_012",
        "prj_002",
        "2026-03-15",
        4.0,
        "Campaign strategy review and client presentation prep",
        False,
        "submitted",
        None,
        "2026-03-15T17:30:00",
        None,
    ),
    (
        "tse_031",
        "usr_005",
        "tsk_003",
        "prj_001",
        "2026-02-21",
        10.0,
        "Extended wireframe session with extra revisions",
        True,
        "rejected",
        "usr_003",
        "2026-02-21T17:00:00",
        "Hours seem excessive for wireframe revisions. Please split into separate entries with more specific descriptions.",
    ),
]

# Budget requests data
BUDGET_REQUESTS_DATA = [
    (
        "bud_001",
        "prj_001",
        "Initial Project Budget",
        "Complete budget for the NovaTech dashboard redesign including design, development, and QA phases.",
        "usr_003",
        "approved",
        2131600.00,
        "2026-01-10T10:00:00Z",
        "usr_001",
        "2026-01-12T10:00:00Z",
        None,
        "usr_009",
        "2026-01-12T14:30:00Z",
        None,
        "Approved with the condition that milestone deliverables are submitted on time.",
    ),
    (
        "bud_002",
        "prj_001",
        "Additional Data Viz Components",
        "Client requested 4 additional custom chart types during design phase that were not in the original scope.",
        "usr_003",
        "approved",
        316400.00,
        "2026-02-20T11:00:00Z",
        "usr_002",
        "2026-02-21T09:00:00Z",
        None,
        "usr_009",
        "2026-02-22T09:15:00Z",
        None,
        None,
    ),
    (
        "bud_003",
        "prj_002",
        "Campaign Production Budget",
        "Production budget for video shoots, photography, and campaign asset creation.",
        "usr_004",
        "approved",
        5998000.00,
        "2026-01-25T10:00:00Z",
        "usr_001",
        "2026-01-26T10:00:00Z",
        None,
        "usr_010",
        "2026-01-28T16:00:00Z",
        None,
        None,
    ),
    (
        "bud_004",
        "prj_002",
        "Extra Video Editing - Behind the Scenes",
        "Client wants a behind-the-scenes video for social media in addition to the planned campaign videos.",
        "usr_004",
        "pending",
        500000.00,
        "2026-03-10T14:00:00Z",
        None,
        None,
        None,
        None,
        None,
        None,
        None,
    ),
    (
        "bud_005",
        "prj_003",
        "App Design Project Budget",
        "Budget for the complete FoodieApp mobile design including research, wireframes, UI design, and design system.",
        "usr_003",
        "approved",
        2330000.00,
        "2026-01-14T09:00:00Z",
        "usr_002",
        "2026-01-14T14:00:00Z",
        None,
        None,
        None,
        None,
        None,
    ),
    (
        "bud_006",
        "prj_004",
        "Initial Launch Budget",
        "Budget for product design, marketing assets, and launch campaign for the FitPulse app.",
        "usr_004",
        "pending",
        4664000.00,
        "2026-03-10T10:00:00Z",
        None,
        None,
        None,
        None,
        None,
        None,
        None,
    ),
]

# Budget line items data
BUDGET_LINE_ITEMS_DATA = [
    (
        "bli_001",
        "bud_001",
        "UX Research & Strategy",
        "strategy",
        1,
        500000.00,
        500000.00,
    ),
    (
        "bli_002",
        "bud_001",
        "UI/UX Design (Design, Prototype, Design System)",
        "design",
        80,
        10400.00,
        832000.00,
    ),
    (
        "bli_003",
        "bud_001",
        "Front-End Development",
        "development",
        56,
        12500.00,
        700000.00,
    ),
    ("bli_004", "bud_001", "QA & Accessibility Audit", "other", 12, 8300.00, 99600.00),
    (
        "bli_005",
        "bud_002",
        "Custom Chart Component Design (4 types)",
        "design",
        16,
        10400.00,
        166400.00,
    ),
    (
        "bli_006",
        "bud_002",
        "Custom Chart Component Development",
        "development",
        12,
        12500.00,
        150000.00,
    ),
    (
        "bli_007",
        "bud_003",
        "Brand Strategy & Research",
        "strategy",
        1,
        666000.00,
        666000.00,
    ),
    (
        "bli_008",
        "bud_003",
        "Campaign Creative Direction",
        "design",
        1,
        833000.00,
        833000.00,
    ),
    (
        "bli_009",
        "bud_003",
        "Video Production (3 videos)",
        "production",
        1,
        2000000.00,
        2000000.00,
    ),
    (
        "bli_010",
        "bud_003",
        "Photography (24 products)",
        "production",
        1,
        1000000.00,
        1000000.00,
    ),
    (
        "bli_011",
        "bud_003",
        "Social Media Asset Design",
        "design",
        1,
        666000.00,
        666000.00,
    ),
    ("bli_012", "bud_003", "Copywriting", "strategy", 1, 500000.00, 500000.00),
    (
        "bli_013",
        "bud_003",
        "Animation & Motion Graphics",
        "production",
        1,
        333000.00,
        333000.00,
    ),
    (
        "bli_014",
        "bud_004",
        "Behind-the-Scenes Video Production",
        "production",
        1,
        375000.00,
        375000.00,
    ),
    (
        "bli_015",
        "bud_004",
        "Social Media Edits (3 cuts)",
        "design",
        1,
        125000.00,
        125000.00,
    ),
    (
        "bli_016",
        "bud_005",
        "User Research & Strategy",
        "strategy",
        1,
        416000.00,
        416000.00,
    ),
    (
        "bli_017",
        "bud_005",
        "Wireframing & Prototyping",
        "design",
        1,
        583000.00,
        583000.00,
    ),
    ("bli_018", "bud_005", "UI Design (18 screens)", "design", 1, 833000.00, 833000.00),
    (
        "bli_019",
        "bud_005",
        "Design System & Handoff",
        "design",
        1,
        498000.00,
        498000.00,
    ),
    (
        "bli_020",
        "bud_006",
        "Market Research & Strategy",
        "strategy",
        1,
        666000.00,
        666000.00,
    ),
    ("bli_021", "bud_006", "Product UX/UI Design", "design", 1, 1500000.00, 1500000.00),
    (
        "bli_022",
        "bud_006",
        "Landing Page Design & Build",
        "development",
        1,
        500000.00,
        500000.00,
    ),
    (
        "bli_023",
        "bud_006",
        "Launch Video Production",
        "production",
        1,
        666000.00,
        666000.00,
    ),
    (
        "bli_024",
        "bud_006",
        "Social Media & Ad Creatives",
        "design",
        1,
        416000.00,
        416000.00,
    ),
    (
        "bli_025",
        "bud_006",
        "Motion Graphics & Animation",
        "production",
        1,
        500000.00,
        500000.00,
    ),
    ("bli_026", "bud_006", "App Store Assets", "design", 1, 416000.00, 416000.00),
]

# Expenses data
EXPENSES_DATA = [
    (
        "exp_001",
        "prj_001",
        "Figma Team License (3 months)",
        "software",
        45000.00,
        "2026-01-15",
        "usr_003",
        "verified",
        None,
    ),
    (
        "exp_002",
        "prj_001",
        "Stock Photography & Illustrations",
        "materials",
        12500.00,
        "2026-01-20",
        "usr_003",
        "verified",
        None,
    ),
    (
        "exp_003",
        "prj_001",
        "Client Workshop - Venue & Catering",
        "other",
        28000.00,
        "2026-02-01",
        "usr_005",
        "verified",
        "Kickoff workshop with NovaTech stakeholders",
    ),
    (
        "exp_004",
        "prj_001",
        "Accessibility Testing Tool Subscription",
        "software",
        8500.00,
        "2026-02-15",
        "usr_003",
        "verified",
        None,
    ),
    (
        "exp_005",
        "prj_001",
        "Developer Machine Rental",
        "other",
        15000.00,
        "2026-03-01",
        "usr_005",
        "submitted",
        "Extra MacBook for additional dev resource",
    ),
    (
        "exp_006",
        "prj_002",
        "Studio Rental - Day 1",
        "production",
        75000.00,
        "2026-02-05",
        "usr_004",
        "verified",
        None,
    ),
    (
        "exp_007",
        "prj_002",
        "Photography Equipment Hire",
        "production",
        35000.00,
        "2026-02-05",
        "usr_004",
        "verified",
        None,
    ),
    (
        "exp_008",
        "prj_002",
        "Travel - Location Scouting (Mumbai)",
        "travel",
        18000.00,
        "2026-02-10",
        "usr_006",
        "verified",
        None,
    ),
    (
        "exp_009",
        "prj_002",
        "Video Editing Software License",
        "software",
        22000.00,
        "2026-02-12",
        "usr_004",
        "verified",
        None,
    ),
    (
        "exp_010",
        "prj_002",
        "Props & Set Materials",
        "materials",
        45000.00,
        "2026-02-18",
        "usr_006",
        "verified",
        None,
    ),
    (
        "exp_011",
        "prj_002",
        "Talent Fees - Supporting Cast",
        "production",
        60000.00,
        "2026-02-25",
        "usr_004",
        "disputed",
        "Agency disputes talent fee amount; awaiting revised invoice",
    ),
    (
        "exp_012",
        "prj_003",
        "Maze Usability Testing Plan",
        "software",
        9000.00,
        "2026-01-20",
        "usr_003",
        "verified",
        None,
    ),
    (
        "exp_013",
        "prj_003",
        "User Interview Incentives (10 participants)",
        "other",
        15000.00,
        "2026-01-22",
        "usr_003",
        "verified",
        None,
    ),
    (
        "exp_014",
        "prj_003",
        "Icon Library License",
        "materials",
        6500.00,
        "2026-02-05",
        "usr_003",
        "verified",
        None,
    ),
    (
        "exp_015",
        "prj_003",
        "Prototype Review Workshop",
        "other",
        8000.00,
        "2026-02-28",
        "usr_003",
        "submitted",
        "Café booking and snacks for client review session",
    ),
    (
        "exp_016",
        "prj_004",
        "Market Research Report Purchase",
        "strategy",
        35000.00,
        "2026-03-01",
        "usr_004",
        "verified",
        None,
    ),
    (
        "exp_017",
        "prj_004",
        "Stock Video & Photo Assets",
        "materials",
        20000.00,
        "2026-03-05",
        "usr_004",
        "verified",
        None,
    ),
    (
        "exp_018",
        "prj_004",
        "Ad Platform Credits (Meta + Google)",
        "other",
        50000.00,
        "2026-03-10",
        "usr_004",
        "submitted",
        "Initial ad spend for launch campaign",
    ),
]

# Briefs data
BRIEFS_DATA = [
    (
        "brf_001",
        "prj_001",
        2,
        "approved",
        "usr_003",
        "2026-01-20T10:00:00Z",
        "usr_009",
        "2026-01-22T14:30:00Z",
        "2026-01-21",
        "2026-01-23",
        "2026-01-12T09:00:00Z",
        "2026-01-22T14:30:00Z",
    ),
    (
        "brf_002",
        "prj_002",
        1,
        "pending_approval",
        "usr_004",
        "2026-02-10T09:00:00Z",
        None,
        None,
        "2026-02-15",
        "2026-02-18",
        "2026-02-05T10:00:00Z",
        "2026-02-10T09:00:00Z",
    ),
    (
        "brf_003",
        "prj_003",
        1,
        "draft",
        None,
        None,
        None,
        None,
        None,
        None,
        "2026-01-18T14:00:00Z",
        "2026-01-25T11:30:00Z",
    ),
]

# Brief versions data
BRIEF_VERSIONS_DATA = [
    (
        "brv_001",
        "brf_001",
        1,
        "Redesign NovaTech's analytics dashboard with a modern, data-driven approach. The existing dashboard is outdated and lacks key features.",
        "Create a high-performance analytics dashboard with real-time data visualization, improved UX, and full accessibility compliance (WCAG 2.1 AA).",
        "Enterprise clients, data analysts, and C-suite executives who rely on real-time metrics for decision-making.",
        [
            "Complete UI/UX design system",
            "Interactive dashboard wireframes and mockups",
            "Data visualization component library",
            "Responsive layouts for desktop, tablet, and mobile",
            "Accessibility audit report and compliance documentation",
        ],
        "Use NovaTech's existing color palette (primary: #1E3A5F, accent: #3B82F6). Typography: Inter for headings, Source Sans Pro for body. Maintain clean, enterprise-grade aesthetic.",
        "Focus on clarity, data accessibility, and real-time insights. Avoid jargon — present complex data in digestible visual formats.",
        [
            "Web dashboard (primary)",
            "Mobile-responsive views",
            "Email reports (summary views)",
        ],
        "Must integrate with existing REST API and WebSocket endpoints. Support for dark mode is a nice-to-have but not required for v1.",
        "Phase 1 — Research & wireframes: 2 weeks. Phase 2 — Design system & mockups: 3 weeks. Phase 3 — Component library & handoff: 2 weeks.",
        "Total budget ₹37.5L. Breakdown: design ₹15L, development ₹18L, QA & testing ₹4.5L.",
        "usr_003",
        "2026-01-15T16:00:00Z",
        "Initial brief created from kickoff meeting notes",
    ),
    (
        "brv_002",
        "brf_001",
        2,
        "Redesign NovaTech's analytics dashboard with enhanced real-time capabilities, custom widget support, and role-based dashboard views.",
        "Create a high-performance analytics dashboard with real-time data visualization, improved UX, full accessibility compliance (WCAG 2.1 AA), and role-based custom dashboard views.",
        "Enterprise clients, data analysts, team leads, and C-suite executives who rely on real-time metrics for decision-making.",
        [
            "Complete UI/UX design system",
            "Interactive dashboard wireframes and mockups",
            "Data visualization component library",
            "Responsive layouts for desktop, tablet, and mobile",
            "Role-based dashboard template system",
            "Accessibility audit report and compliance documentation",
        ],
        "Use NovaTech's existing color palette (primary: #1E3A5F, accent: #3B82F6). Typography: Inter for headings, Source Sans Pro for body. Dark mode support required. Maintain clean, enterprise-grade aesthetic.",
        "Focus on clarity, data accessibility, real-time insights, and personalization. Present complex data in digestible visual formats tailored to each user role.",
        [
            "Web dashboard (primary)",
            "Mobile-responsive views",
            "Email reports (summary views)",
        ],
        "Must integrate with existing REST API and WebSocket endpoints. Dark mode is now required for v1. Role-based views are a new addition — admin, analyst, and executive templates.",
        "Phase 1 — Research & wireframes: 2 weeks (done). Phase 2 — Design system & mockups: 3 weeks. Phase 3 — Component library & handoff: 2 weeks. Phase 4 — Role-based views: 1 week.",
        "Total budget ₹37.5L. Breakdown: design ₹16L, development ₹17L, QA & testing ₹4.5L. Added scope: role-based views covered within existing budget.",
        "usr_003",
        "2026-01-20T10:00:00Z",
        "Added role-based dashboard views, dark mode requirement, and updated deliverables and timeline",
    ),
    (
        "brv_003",
        "brf_002",
        1,
        "Launch a comprehensive Spring/Summer brand campaign for Lumière Fashion featuring video production, photography, and multi-channel digital assets.",
        "Increase brand awareness by 40% among the 25-40 age demographic. Drive a 25% increase in online store traffic during the campaign period. Position Lumière as a premium sustainable fashion brand.",
        "Fashion-conscious women aged 25-40, urban professionals, sustainability-aware consumers in Tier 1 and Tier 2 cities.",
        [
            "Brand strategy document and campaign brief",
            "Hero video (30s, 15s, 6s cuts)",
            "Product photography (50+ hero shots)",
            "Social media content kit (Instagram, YouTube, Pinterest)",
            "Email campaign templates (launch + follow-up)",
            "Print-ready campaign assets",
            "Landing page design",
        ],
        "Lumière's palette: ivory (#FFFFF0), sage (#9CAF88), charcoal (#36454F), gold (#CFB53B). Typography: Playfair Display for headlines, DM Sans for body. Aesthetic: minimalist, editorial, luxury. Photography style: natural lighting, lifestyle-focused.",
        "Elegance meets sustainability. Every piece tells a story of conscious craftsmanship. 'Wear the Change' — Spring/Summer 2026 tagline.",
        [
            "Instagram (Reels, Stories, Feed)",
            "YouTube (hero video, behind-the-scenes)",
            "Pinterest (lookbooks, mood boards)",
            "Email (launch sequence, VIP early access)",
            "Landing page (campaign microsite)",
        ],
        "All photography must reflect diversity in body types and skin tones. Video must include behind-the-scenes content of the manufacturing process to highlight sustainability. No stock imagery — all original production.",
        "Pre-production: 2 weeks (Feb 10-24). Production (photo + video shoot): 1 week (Feb 24-Mar 3). Post-production & asset creation: 3 weeks (Mar 3-24). Campaign launch: Mar 25.",
        "Total budget ₹60L. Photography: ₹12L. Video production: ₹20L. Social media assets: ₹8L. Print materials: ₹6L. Landing page & email: ₹5L. Strategy & management: ₹9L.",
        "usr_004",
        "2026-02-10T09:00:00Z",
        "Initial brief submitted for client approval after internal review",
    ),
    (
        "brv_004",
        "brf_003",
        1,
        "Design an end-to-end mobile app UI for FoodieApp covering user research, wireframing, high-fidelity UI design, and a comprehensive design system for iOS and Android platforms.",
        "Create an intuitive food ordering and discovery experience that reduces average order time by 30%. Support restaurant discovery, menu browsing, ordering, and post-order tracking. Design for accessibility and offline capability.",
        "Urban food enthusiasts aged 18-45, frequent diners, food delivery users, and restaurant owners who manage their listings through the app.",
        [
            "User research report and persona definitions",
            "Information architecture and user flow diagrams",
            "Low-fidelity wireframes (all key screens)",
            "High-fidelity UI designs (iOS + Android)",
            "Interactive prototype (Figma)",
            "Comprehensive design system with component library",
            "Developer handoff documentation",
        ],
        "FoodieApp palette: warm orange (#FF6B35), fresh green (#2EC4B6), cream (#FFF8F0), dark text (#2D3436). Typography: Poppins for headings, Nunito for body. Style: friendly, vibrant, appetizing. Icon style: rounded, playful.",
        "Discover, Order, Enjoy — your food journey simplified. Emphasize speed, variety, and local flavors. 'Every meal matters' core message.",
        [
            "iOS app (primary)",
            "Android app (primary)",
            "Admin dashboard (secondary — separate project)",
        ],
        "Must follow Apple Human Interface Guidelines and Material Design 3. Dark mode support required. Design should work seamlessly for both B2C (ordering) and B2B (restaurant management) flows.",
        "User research & personas: 1 week (Jan 20-27). Wireframing: 1.5 weeks (Jan 27-Feb 7). High-fidelity design: 2 weeks (Feb 7-21). Design system: 1 week (Feb 21-28). Handoff & documentation: 0.5 weeks (Feb 28-Mar 6).",
        "Total budget ₹23.3L. User research: ₹3L. UI/UX design: ₹12L. Design system: ₹5L. Prototyping: ₹2L. Documentation: ₹1.3L.",
        "usr_003",
        "2026-01-25T11:30:00Z",
        "Updated deliverables and timeline after initial wireframe review with PM",
    ),
]

# Brief attachments data
BRIEF_ATTACHMENTS_DATA = [
    (
        "bat_001",
        "brv_001",
        "NovaTech Brand Guidelines v3.pdf",
        "document",
        "email",
        "/files/novatech-brand-guidelines.pdf",
        "usr_009",
        "2026-01-12T09:00:00Z",
        "Brand guidelines sent via email from the client",
    ),
    (
        "bat_002",
        "brv_001",
        "Current Dashboard Screenshots.zip",
        "file",
        "email",
        "/files/novatech-current-dashboards.zip",
        "usr_009",
        "2026-01-12T09:05:00Z",
        "Screenshots of the existing dashboard for reference",
    ),
    (
        "bat_003",
        "brv_001",
        "Kickoff Call Recording.mp3",
        "audio",
        "call",
        "/files/novatech-kickoff-call.mp3",
        "usr_003",
        "2026-01-13T11:00:00Z",
        "Initial kickoff call with NovaTech stakeholders discussing requirements",
    ),
    (
        "bat_004",
        "brv_002",
        "NovaTech Brand Guidelines v3.pdf",
        "document",
        "email",
        "/files/novatech-brand-guidelines.pdf",
        "usr_009",
        "2026-01-12T09:00:00Z",
        "Brand guidelines sent via email from the client",
    ),
    (
        "bat_005",
        "brv_002",
        "Current Dashboard Screenshots.zip",
        "file",
        "email",
        "/files/novatech-current-dashboards.zip",
        "usr_009",
        "2026-01-12T09:05:00Z",
        "Screenshots of the existing dashboard for reference",
    ),
    (
        "bat_006",
        "brv_002",
        "Kickoff Call Recording.mp3",
        "audio",
        "call",
        "/files/novatech-kickoff-call.mp3",
        "usr_003",
        "2026-01-13T11:00:00Z",
        "Initial kickoff call with NovaTech stakeholders discussing requirements",
    ),
    (
        "bat_007",
        "brv_002",
        "Role Requirements Email Thread.eml",
        "document",
        "email",
        "/files/novatech-role-requirements.eml",
        "usr_003",
        "2026-01-18T14:20:00Z",
        "Email thread with client detailing role-based view requirements",
    ),
    (
        "bat_008",
        "brv_002",
        "Competitor Analysis — Dashboard UI.pdf",
        "document",
        "meeting",
        "/files/novatech-competitor-analysis.pdf",
        "usr_003",
        "2026-01-19T10:00:00Z",
        "Competitive analysis of dashboard UIs from Tableau, Looker, and Metabase",
    ),
    (
        "bat_009",
        "brv_003",
        "Lumière Spring Collection Lookbook.pdf",
        "document",
        "email",
        "/files/lumiere-spring-lookbook.pdf",
        "usr_010",
        "2026-02-05T10:00:00Z",
        "Spring/Summer 2026 collection lookbook from the client",
    ),
    (
        "bat_010",
        "brv_003",
        "Brand Vision — Client Interview.mp3",
        "audio",
        "call",
        "/files/lumiere-brand-vision-interview.mp3",
        "usr_004",
        "2026-02-06T15:00:00Z",
        "Recording of 1-hour interview with Meera Desai discussing brand vision",
    ),
    (
        "bat_011",
        "brv_003",
        "Previous Campaign Performance Report.xlsx",
        "document",
        "direct",
        "/files/lumiere-prev-campaign-report.xlsx",
        "usr_010",
        "2026-02-07T09:30:00Z",
        "Performance data from last year's Diwali campaign for benchmarking",
    ),
    (
        "bat_012",
        "brv_003",
        "Mood Board — Spring Aesthetic.png",
        "image",
        "meeting",
        "/files/lumiere-mood-board-spring.png",
        "usr_004",
        "2026-02-08T16:00:00Z",
        "Mood board created during the creative direction meeting",
    ),
    (
        "bat_013",
        "brv_004",
        "FoodieApp Product Requirements.docx",
        "document",
        "message",
        "/files/foodieapp-prd.docx",
        "usr_009",
        "2026-01-18T14:00:00Z",
        "Product requirements document shared via Slack",
    ),
    (
        "bat_014",
        "brv_004",
        "Competitor App Screenshots Collection.png",
        "image",
        "direct",
        "/files/foodieapp-competitor-screenshots.png",
        "usr_009",
        "2026-01-19T10:00:00Z",
        "Screenshots from Zomato, Swiggy, and UberEats for competitive analysis",
    ),
    (
        "bat_015",
        "brv_004",
        "Initial Requirements Call Notes.txt",
        "document",
        "meeting",
        "/files/foodieapp-req-meeting-notes.txt",
        "usr_003",
        "2026-01-20T11:00:00Z",
        "Meeting notes from the requirements gathering session",
    ),
]

# Deliverables data
DELIVERABLES_DATA = [
    (
        "dlv_001",
        "prj_001",
        "ms_002",
        "tsk_003",
        "Dashboard Wireframes",
        "Complete wireframe set for all 12 dashboard screens including navigation flows.",
        "usr_011",
        "approved",
        "2.0",
        "usr_009",
        "2026-02-04T15:00:00Z",
    ),
    (
        "dlv_002",
        "prj_001",
        "ms_002",
        "tsk_004",
        "Dashboard High-Fidelity Mockups",
        "Pixel-perfect mockups for all dashboard views with data visualization components.",
        "usr_011",
        "in_review",
        "2.0",
        None,
        None,
    ),
    (
        "dlv_003",
        "prj_001",
        "ms_002",
        "tsk_009",
        "Interactive Prototype",
        "Clickable prototype demonstrating key user flows for stakeholder review.",
        "usr_011",
        "in_review",
        "1.0",
        None,
        None,
    ),
    (
        "dlv_004",
        "prj_002",
        "ms_006",
        "tsk_013",
        "Campaign Concept Presentation",
        "Presentation deck with 3 campaign concepts, mood boards, and creative direction.",
        "usr_005",
        "approved",
        "2.0",
        "usr_010",
        "2026-02-20T16:30:00Z",
    ),
    (
        "dlv_005",
        "prj_002",
        "ms_007",
        "tsk_017",
        "Social Media Asset Pack",
        "Complete set of social media assets for Instagram, TikTok, Facebook, and Pinterest.",
        "usr_011",
        "in_review",
        "2.0",
        None,
        None,
    ),
    (
        "dlv_006",
        "prj_003",
        "ms_010",
        "tsk_023",
        "Mobile Wireframes",
        "Complete wireframe set for all 18 screens of the FoodieApp mobile experience.",
        "usr_011",
        "approved",
        "1.0",
        "usr_003",
        "2026-02-06T10:00:00Z",
    ),
    (
        "dlv_007",
        "prj_003",
        "ms_011",
        "tsk_025",
        "UI Design - Core Screens",
        "High-fidelity mockups for the core ordering flow and key secondary screens.",
        "usr_011",
        "in_progress",
        "1.0",
        None,
        None,
    ),
    (
        "dlv_008",
        "prj_004",
        "ms_014",
        "tsk_030",
        "UX Flow Diagrams",
        "Core user flow diagrams for onboarding, workout tracking, and social features.",
        "usr_016",
        "in_progress",
        "1.0",
        None,
        None,
    ),
]

# Deliverable versions data
DELIVERABLE_VERSIONS_DATA = [
    (
        "dvr_001",
        "dlv_001",
        "1.0",
        "usr_011",
        "2026-02-01T16:00:00Z",
        "Initial wireframe set — 12 screens",
        "/files/novatech-wireframes-v1.fig",
        "approved",
        "usr_009",
        "2026-02-02T10:00:00Z",
        "approved",
        "usr_003",
        "2026-02-03T14:00:00Z",
    ),
    (
        "dvr_002",
        "dlv_001",
        "2.0",
        "usr_011",
        "2026-02-04T14:00:00Z",
        "Added filter panel and improved navigation flow based on feedback",
        "/files/novatech-wireframes-v2.fig",
        "approved",
        "usr_009",
        "2026-02-04T14:30:00Z",
        "approved",
        "usr_003",
        "2026-02-04T15:00:00Z",
    ),
    (
        "dvr_003",
        "dlv_002",
        "1.0",
        "usr_011",
        "2026-02-07T11:00:00Z",
        "First pass — dark mode only",
        "/files/novatech-mockups-v1.fig",
        "approved",
        "usr_009",
        "2026-02-08T10:00:00Z",
        "approved",
        "usr_003",
        "2026-02-09T14:00:00Z",
    ),
    (
        "dvr_004",
        "dlv_002",
        "2.0",
        "usr_011",
        "2026-02-10T10:00:00Z",
        "Added light mode option, updated color palette per client feedback",
        "/files/novatech-mockups-v2.fig",
        "approved",
        "usr_009",
        "2026-02-10T15:00:00Z",
        "pending",
        None,
        None,
    ),
    (
        "dvr_005",
        "dlv_003",
        "1.0",
        "usr_011",
        "2026-02-12T16:00:00Z",
        "Prototype with 4 key flows: dashboard overview, analytics drill-down, report export, and settings",
        "/files/novatech-prototype-v1.fig",
        "pending",
        None,
        None,
        "pending",
        None,
        None,
    ),
    (
        "dvr_006",
        "dlv_004",
        "1.0",
        "usr_005",
        "2026-02-16T15:00:00Z",
        "Initial 3 concepts: Minimalist, Bold & Colorful, Classic Elegance",
        "/files/lumiere-concepts-v1.pdf",
        "approved",
        "usr_010",
        "2026-02-17T10:00:00Z",
        "approved",
        "usr_008",
        "2026-02-18T14:00:00Z",
    ),
    (
        "dvr_007",
        "dlv_004",
        "2.0",
        "usr_005",
        "2026-02-18T11:00:00Z",
        "Refined Concept B (Minimalist) based on client feedback — gold & cream palette",
        "/files/lumiere-concepts-v2.pdf",
        "approved",
        "usr_010",
        "2026-02-19T10:00:00Z",
        "approved",
        "usr_008",
        "2026-02-20T16:30:00Z",
    ),
    (
        "dvr_008",
        "dlv_005",
        "1.0",
        "usr_011",
        "2026-03-14T14:00:00Z",
        "Initial assets — 1:1 and 16:9 formats",
        "/files/lumiere-social-v1.zip",
        "approved",
        "usr_010",
        "2026-03-15T10:00:00Z",
        "approved",
        "usr_008",
        "2026-03-16T14:00:00Z",
    ),
    (
        "dvr_009",
        "dlv_005",
        "2.0",
        "usr_011",
        "2026-03-17T17:00:00Z",
        "Added 9:16 vertical formats for Reels and TikTok per feedback",
        "/files/lumiere-social-v2.zip",
        "pending",
        None,
        None,
        "pending",
        None,
        None,
    ),
    (
        "dvr_010",
        "dlv_006",
        "1.0",
        "usr_011",
        "2026-02-06T15:00:00Z",
        "All 18 screens: onboarding, home, search, restaurant, menu, cart, checkout, orders, profile",
        "/files/foodieapp-wireframes.fig",
        "approved",
        "usr_009",
        "2026-02-06T16:00:00Z",
        "approved",
        "usr_003",
        "2026-02-06T17:00:00Z",
    ),
    (
        "dvr_011",
        "dlv_007",
        "1.0",
        "usr_011",
        "2026-02-18T10:00:00Z",
        "First pass — home, search, restaurant detail, and checkout screens",
        "/files/foodieapp-ui-v1.fig",
        "pending",
        None,
        None,
        "pending",
        None,
        None,
    ),
    (
        "dvr_012",
        "dlv_008",
        "1.0",
        "usr_016",
        "2026-03-28T16:00:00Z",
        "User flows for onboarding, workout tracking, progress dashboard, and social features",
        "/files/fitpulse-ux-flows-v1.fig",
        "pending",
        None,
        None,
        "pending",
        None,
        None,
    ),
]

# Comments data
COMMENTS_DATA = [
    (
        "cmt_001",
        "tsk_003",
        None,
        None,
        None,
        "usr_003",
        "Wireframes look solid. Can we add a quick-filter panel on the dashboard overview? The client mentioned wanting to toggle between date ranges easily.",
        "2026-02-26T10:30:00Z",
        None,
    ),
    (
        "cmt_002",
        "tsk_003",
        None,
        None,
        None,
        "usr_005",
        "Good call — I'll add a filter bar at the top with date range, region, and product line filters. Updated wireframes coming by EOD.",
        "2026-02-26T11:15:00Z",
        "cmt_001",
    ),
    (
        "cmt_003",
        "tsk_004",
        None,
        None,
        None,
        "usr_009",
        "The color palette feels a bit too dark. Can we explore lighter alternatives that still maintain contrast for the data visualizations?",
        "2026-03-05T14:20:00Z",
        None,
    ),
    (
        "cmt_004",
        "tsk_004",
        None,
        None,
        None,
        "usr_005",
        "I've pushed a light mode option alongside the dark mode. Let me know which direction works best — or we could ship both as a toggle.",
        "2026-03-05T16:45:00Z",
        "cmt_003",
    ),
    (
        "cmt_005",
        "tsk_006",
        None,
        None,
        None,
        "usr_003",
        "Prototype is looking great. The data filtering interactions feel smooth. Ready for client presentation tomorrow.",
        "2026-03-14T09:00:00Z",
        None,
    ),
    (
        "cmt_006",
        "tsk_013",
        None,
        None,
        None,
        "usr_010",
        "Concept B resonates the most with our brand direction. The minimalist approach feels elevated. Let's refine this one.",
        "2026-03-01T11:00:00Z",
        None,
    ),
    (
        "cmt_007",
        "tsk_013",
        None,
        None,
        None,
        "usr_003",
        "Agreed — Concept B it is. Jordan, can you push the mood board further with the gold and cream tones Isabelle mentioned?",
        "2026-03-01T13:30:00Z",
        "cmt_006",
    ),
    (
        "cmt_008",
        "tsk_017",
        None,
        None,
        None,
        "usr_004",
        "Social assets are looking sharp. Can we get vertical versions (9:16) for Reels and TikTok? The current ones are all 1:1 and 16:9.",
        "2026-04-07T15:10:00Z",
        None,
    ),
    (
        "cmt_009",
        "tsk_017",
        None,
        None,
        None,
        "usr_005",
        "On it — creating 9:16 versions of all key visuals. Will have them ready by tomorrow morning.",
        "2026-04-07T16:00:00Z",
        "cmt_008",
    ),
    (
        "cmt_010",
        "tsk_021",
        None,
        None,
        None,
        "usr_003",
        "Usability test results are in. 4 out of 5 users found the checkout flow intuitive. One suggestion was adding a 'reorder' feature on the home screen.",
        "2026-02-21T17:00:00Z",
        None,
    ),
    (
        "cmt_011",
        "tsk_025",
        None,
        None,
        None,
        "usr_005",
        "First pass of high-fidelity screens is up in Figma. The restaurant detail page is the trickiest — lots of info density. Feedback welcome.",
        "2026-03-06T10:00:00Z",
        None,
    ),
    (
        "cmt_012",
        "tsk_025",
        None,
        None,
        None,
        "usr_006",
        "Looking great. For the restaurant page, could we use a sticky header for the 'Add to Cart' CTA? That way it's always accessible as users scroll through the menu.",
        "2026-03-06T11:30:00Z",
        "cmt_011",
    ),
    (
        "cmt_013",
        None,
        "prj_001",
        None,
        None,
        "usr_009",
        "Kickoff meeting went well. Team seems aligned on the direction. Looking forward to seeing the wireframes.",
        "2026-01-16T09:30:00Z",
        None,
    ),
    (
        "cmt_014",
        None,
        "prj_001",
        None,
        None,
        "usr_003",
        "Update: Discovery phase is on track. User interviews are revealing some interesting patterns around dashboard fatigue — users want customizable views.",
        "2026-02-10T14:00:00Z",
        None,
    ),
    (
        "cmt_015",
        None,
        "prj_002",
        None,
        None,
        "usr_010",
        "The spring collection samples just arrived at the studio. Photography schedule confirmed for March 20-22.",
        "2026-03-10T08:45:00Z",
        None,
    ),
    (
        "cmt_016",
        None,
        "prj_004",
        None,
        None,
        "usr_004",
        "Project kickoff scheduled for March 15. Client wants to see the initial concept deck by March 25. Tight timeline but doable.",
        "2026-03-12T16:30:00Z",
        None,
    ),
]

# Notifications data
NOTIFICATIONS_DATA = [
    (
        "ntf_001",
        "usr_001",
        "timesheet_pending",
        "Timesheets Awaiting Approval",
        "3 timesheet entries are pending your approval across NovaTech and Lumière projects.",
        "warning",
        False,
        "2026-03-18T09:00:00Z",
        "/timesheets",
    ),
    (
        "ntf_002",
        "usr_001",
        "budget_threshold",
        "Budget Alert: Lumière Spring Campaign",
        "Budget utilization has reached 85%. Review spending before further commitments.",
        "urgent",
        False,
        "2026-03-17T14:30:00Z",
        "/projects/prj_002",
    ),
    (
        "ntf_003",
        "usr_001",
        "milestone_deadline",
        "Milestone Approaching: Development & QA",
        "The Development & QA milestone for NovaTech Dashboard Redesign is due in 3 days.",
        "warning",
        True,
        "2026-03-15T10:00:00Z",
        "/milestones",
    ),
    (
        "ntf_004",
        "usr_001",
        "overload_warning",
        "Team Capacity Alert",
        "Riya Malhotra is approaching maximum capacity with 42h assigned across 3 projects.",
        "warning",
        False,
        "2026-03-16T11:00:00Z",
        "/tasks/new",
    ),
    (
        "ntf_005",
        "usr_002",
        "timesheet_pending",
        "Timesheets Awaiting Approval",
        "2 PM timesheet entries are pending your approval.",
        "warning",
        False,
        "2026-03-18T08:30:00Z",
        "/timesheets",
    ),
    (
        "ntf_006",
        "usr_002",
        "budget_threshold",
        "Budget Review Needed",
        "FoodieApp Mobile Design budget utilization is at 78%. Monitor closely.",
        "info",
        True,
        "2026-03-14T16:00:00Z",
        "/projects/prj_003",
    ),
    (
        "ntf_007",
        "usr_003",
        "timesheet_pending",
        "Timesheet Pending Approval",
        "Karthik Iyer submitted 4h of competitive analysis work for NovaTech Dashboard.",
        "warning",
        False,
        "2026-03-18T10:00:00Z",
        "/timesheets",
    ),
    (
        "ntf_008",
        "usr_003",
        "task_assigned",
        "Task Assigned: High-Fidelity Mockups",
        "Riya Malhotra is working on High-Fidelity Mockups for NovaTech Dashboard Redesign.",
        "info",
        True,
        "2026-03-12T09:00:00Z",
        "/tasks/tsk_004",
    ),
    (
        "ntf_009",
        "usr_003",
        "milestone_deadline",
        "Milestone Due Soon",
        "Final Delivery milestone for NovaTech Dashboard Redesign is due on March 20.",
        "urgent",
        False,
        "2026-03-17T08:00:00Z",
        "/milestones",
    ),
    (
        "ntf_010",
        "usr_004",
        "timesheet_pending",
        "Timesheet Pending Approval",
        "Neha Sharma submitted 5h of social media copy work for Lumière Spring Campaign.",
        "warning",
        False,
        "2026-03-19T10:00:00Z",
        "/timesheets",
    ),
    (
        "ntf_011",
        "usr_004",
        "milestone_deadline",
        "Milestone Approaching: Production",
        "Production milestone for Lumière Spring Campaign is due in 3 days.",
        "urgent",
        False,
        "2026-03-18T07:00:00Z",
        "/milestones",
    ),
    (
        "ntf_012",
        "usr_004",
        "overload_warning",
        "Team Capacity Alert",
        "Sneha Joshi has 24h of estimated work this week across Lumière and FitPulse projects.",
        "warning",
        True,
        "2026-03-16T15:00:00Z",
        "/tasks/new",
    ),
    (
        "ntf_013",
        "usr_005",
        "task_assigned",
        "New Task: Launch Campaign Assets",
        "You have been assigned Launch Campaign Assets for the Lumière Spring Campaign.",
        "info",
        False,
        "2026-03-18T11:00:00Z",
        "/tasks/tsk_018",
    ),
    (
        "ntf_014",
        "usr_005",
        "timesheet_pending",
        "Timesheet Submitted",
        "Your timesheet entry for UI Design - Core Screens has been submitted for approval.",
        "info",
        True,
        "2026-03-03T17:00:00Z",
        "/timesheets",
    ),
    (
        "ntf_015",
        "usr_006",
        "task_assigned",
        "New Task: API Integration & Data Layer",
        "You have been assigned API Integration & Data Layer for NovaTech Dashboard Redesign.",
        "info",
        False,
        "2026-03-10T09:00:00Z",
        "/tasks/tsk_010",
    ),
    (
        "ntf_016",
        "usr_007",
        "task_assigned",
        "New Task: Market Research",
        "You have been assigned Market Research for the FitPulse App Launch project.",
        "info",
        False,
        "2026-03-15T08:00:00Z",
        "/tasks/tsk_028",
    ),
    (
        "ntf_017",
        "usr_008",
        "task_assigned",
        "New Task: Launch Video",
        "You have been assigned Launch Video for the FitPulse App Launch project.",
        "info",
        False,
        "2026-03-16T09:00:00Z",
        "/tasks/tsk_033",
    ),
    (
        "ntf_018",
        "usr_008",
        "overload_warning",
        "Capacity Alert",
        "You have 26h of estimated work across Lumière and FitPulse projects. Consider rescheduling.",
        "urgent",
        False,
        "2026-03-17T10:00:00Z",
        "/tasks",
    ),
    (
        "ntf_019",
        "usr_009",
        "milestone_deadline",
        "Project Update: NovaTech Dashboard",
        "The Development & QA milestone is progressing well. Expected completion by March 20.",
        "info",
        True,
        "2026-03-15T12:00:00Z",
        "/projects/prj_001",
    ),
    (
        "ntf_020",
        "usr_014",
        "task_assigned",
        "New Task: Developer Handoff",
        "You have been assigned Developer Handoff for the FoodieApp Mobile Design project.",
        "info",
        False,
        "2026-03-06T09:00:00Z",
        "/tasks/tsk_027",
    ),
]

# Activity log data
ACTIVITY_LOG_DATA = [
    (
        "act_001",
        "prj_001",
        "usr_003",
        "project_created",
        "Project created and team assigned",
        None,
        "2026-01-10T10:00:00Z",
    ),
    (
        "act_002",
        "prj_001",
        "usr_003",
        "meeting_scheduled",
        "Kickoff meeting scheduled with NovaTech stakeholders",
        None,
        "2026-01-12T09:00:00Z",
    ),
    (
        "act_003",
        "prj_001",
        "usr_001",
        "budget_approved",
        "Initial project budget of $45,000 approved",
        None,
        "2026-01-12T14:30:00Z",
    ),
    (
        "act_004",
        "prj_001",
        "usr_007",
        "task_status_changed",
        'Task "User Research Interviews" marked as done',
        '{"taskId": "tsk_001", "taskTitle": "User Research Interviews"}',
        "2026-02-07T16:00:00Z",
    ),
    (
        "act_005",
        "prj_001",
        "usr_005",
        "task_status_changed",
        'Task "Competitive Analysis" marked as done',
        '{"taskId": "tsk_002", "taskTitle": "Competitive Analysis"}',
        "2026-02-07T17:30:00Z",
    ),
    (
        "act_006",
        "prj_001",
        "usr_003",
        "milestone_completed",
        'Milestone "Discovery & Research" completed',
        '{"milestoneId": "ms_001", "milestoneTitle": "Discovery & Research"}',
        "2026-02-15T18:00:00Z",
    ),
    (
        "act_007",
        "prj_001",
        "usr_005",
        "task_status_changed",
        'Task "Wireframe Design" marked as done',
        '{"taskId": "tsk_003", "taskTitle": "Wireframe Design"}',
        "2026-02-26T12:00:00Z",
    ),
    (
        "act_008",
        "prj_001",
        "usr_005",
        "deliverable_submitted",
        'Deliverable "Dashboard Wireframes" v2.0 submitted for review',
        '{"deliverableId": "dlv_001", "version": "2.0"}',
        "2026-02-26T14:00:00Z",
    ),
    (
        "act_009",
        "prj_001",
        "usr_009",
        "deliverable_approved",
        'Deliverable "Dashboard Wireframes" v2.0 approved',
        '{"deliverableId": "dlv_001", "version": "2.0"}',
        "2026-02-28T15:00:00Z",
    ),
    (
        "act_010",
        "prj_001",
        "usr_002",
        "budget_approved",
        "Additional budget of $3,800 for extra data viz components approved",
        None,
        "2026-02-22T09:15:00Z",
    ),
    (
        "act_011",
        "prj_001",
        "usr_005",
        "file_uploaded",
        'High-fidelity mockups v3.0 uploaded — "Dashboard High-Fidelity Mockups"',
        '{"deliverableId": "dlv_002", "version": "3.0"}',
        "2026-03-10T09:00:00Z",
    ),
    (
        "act_012",
        "prj_001",
        "usr_003",
        "task_status_changed",
        'Task "Interactive Prototype" moved to In Review',
        '{"taskId": "tsk_006", "taskTitle": "Interactive Prototype"}',
        "2026-03-14T09:30:00Z",
    ),
    (
        "act_013",
        "prj_002",
        "usr_004",
        "project_created",
        "Project created for Lumière Spring/Summer campaign",
        None,
        "2026-01-20T10:00:00Z",
    ),
    (
        "act_014",
        "prj_002",
        "usr_001",
        "budget_approved",
        "Campaign production budget of $72,000 approved",
        None,
        "2026-01-28T16:00:00Z",
    ),
    (
        "act_015",
        "prj_002",
        "usr_005",
        "deliverable_approved",
        'Deliverable "Campaign Concept Presentation" v2.0 approved — Concept B selected',
        '{"deliverableId": "dlv_004", "version": "2.0"}',
        "2026-03-01T16:30:00Z",
    ),
    (
        "act_016",
        "prj_002",
        "usr_004",
        "milestone_completed",
        'Milestone "Concept Development" completed',
        '{"milestoneId": "ms_006", "milestoneTitle": "Concept Development"}',
        "2026-03-05T18:00:00Z",
    ),
    (
        "act_017",
        "prj_002",
        "usr_008",
        "task_status_changed",
        'Task "Video Production" moved to In Progress',
        '{"taskId": "tsk_014", "taskTitle": "Video Production"}',
        "2026-03-17T09:00:00Z",
    ),
    (
        "act_018",
        "prj_002",
        "usr_010",
        "comment_added",
        "Client commented on project: photography samples arrived, shoot schedule confirmed",
        None,
        "2026-03-10T08:45:00Z",
    ),
    (
        "act_019",
        "prj_002",
        "usr_004",
        "budget_submitted",
        "Budget request for extra BTS video ($6,000) submitted for approval",
        None,
        "2026-03-10T14:00:00Z",
    ),
    (
        "act_020",
        "prj_002",
        "usr_005",
        "deliverable_submitted",
        'Deliverable "Social Media Asset Pack" v2.0 submitted with vertical formats',
        '{"deliverableId": "dlv_005", "version": "2.0"}',
        "2026-04-07T17:00:00Z",
    ),
    (
        "act_021",
        "prj_003",
        "usr_003",
        "project_created",
        "Project created for FoodieApp mobile design",
        None,
        "2026-01-15T10:00:00Z",
    ),
    (
        "act_022",
        "prj_003",
        "usr_002",
        "budget_approved",
        "App design budget of $28,000 approved",
        None,
        "2026-01-15T11:30:00Z",
    ),
    (
        "act_023",
        "prj_003",
        "usr_003",
        "milestone_completed",
        'Milestone "Research & Strategy" completed',
        '{"milestoneId": "ms_009", "milestoneTitle": "Research & Strategy"}',
        "2026-02-07T18:00:00Z",
    ),
    (
        "act_024",
        "prj_003",
        "usr_003",
        "milestone_completed",
        'Milestone "Wireframing" completed',
        '{"milestoneId": "ms_010", "milestoneTitle": "Wireframing"}',
        "2026-02-21T18:00:00Z",
    ),
    (
        "act_025",
        "prj_003",
        "usr_005",
        "deliverable_submitted",
        'Deliverable "Mobile Wireframes" v1.0 submitted',
        '{"deliverableId": "dlv_006", "version": "1.0"}',
        "2026-02-18T15:00:00Z",
    ),
    (
        "act_026",
        "prj_003",
        "usr_003",
        "deliverable_approved",
        'Deliverable "Mobile Wireframes" v1.0 approved',
        '{"deliverableId": "dlv_006", "version": "1.0"}',
        "2026-02-19T10:00:00Z",
    ),
    (
        "act_027",
        "prj_003",
        "usr_005",
        "file_uploaded",
        'UI Design v1.0 uploaded — "UI Design - Core Screens"',
        '{"deliverableId": "dlv_007", "version": "1.0"}',
        "2026-03-06T10:00:00Z",
    ),
    (
        "act_028",
        "prj_004",
        "usr_004",
        "project_created",
        "Project created for FitPulse app launch",
        None,
        "2026-03-01T10:00:00Z",
    ),
    (
        "act_029",
        "prj_004",
        "usr_004",
        "budget_submitted",
        "Initial launch budget of $56,000 submitted for approval",
        None,
        "2026-03-10T10:00:00Z",
    ),
    (
        "act_030",
        "prj_004",
        "usr_004",
        "meeting_scheduled",
        "Project kickoff meeting scheduled for March 15",
        None,
        "2026-03-12T16:30:00Z",
    ),
]


# =============================================================================
# SEED FUNCTIONS
# =============================================================================


def seed_users(session: Session) -> None:
    """Seed users table."""
    result = session.execute(text("SELECT COUNT(*) FROM users"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Users table already has {count} records, skipping seed")
        return

    logger.info("Seeding users table...")
    for user in USERS_DATA:
        session.execute(
            text("""
            INSERT INTO users (id, email, password, name, role, weekly_capacity, job_title, avatar)
            VALUES (:id, :email, :password, :name, :role, :weekly_capacity, :job_title, :avatar)
        """),
            {
                "id": user[0],
                "email": user[1],
                "password": hash_password(user[2]),
                "name": user[3],
                "role": user[4],
                "weekly_capacity": user[5],
                "job_title": user[6],
                "avatar": user[7],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(USERS_DATA)} users")


def seed_clients(session: Session) -> None:
    """Seed clients table."""
    result = session.execute(text("SELECT COUNT(*) FROM clients"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Clients table already has {count} records, skipping seed")
        return

    logger.info("Seeding clients table...")
    for client in CLIENTS_DATA:
        session.execute(
            text("""
            INSERT INTO clients (id, user_id, name, industry, contact_name, contact_email, contact_phone, address, status, since)
            VALUES (:id, :user_id, :name, :industry, :contact_name, :contact_email, :contact_phone, :address, :status, :since)
        """),
            {
                "id": client[0],
                "user_id": client[1],
                "name": client[2],
                "industry": client[3],
                "contact_name": client[4],
                "contact_email": client[5],
                "contact_phone": client[6],
                "address": client[7],
                "status": client[8],
                "since": parse_date(client[9]),
            },
        )
    session.commit()
    logger.info(f"Seeded {len(CLIENTS_DATA)} clients")


def seed_projects(session: Session) -> None:
    """Seed projects table."""
    result = session.execute(text("SELECT COUNT(*) FROM projects"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Projects table already has {count} records, skipping seed")
        return

    logger.info("Seeding projects table...")
    for project in PROJECTS_DATA:
        session.execute(
            text("""
            INSERT INTO projects (id, name, description, client_id, project_manager_id, status, priority, start_date, end_date, total_budget, currency, tags, created_at, updated_at)
            VALUES (:id, :name, :description, :client_id, :project_manager_id, :status, :priority, :start_date, :end_date, :total_budget, :currency, :tags, :created_at, :updated_at)
        """),
            {
                "id": project[0],
                "name": project[1],
                "description": project[2],
                "client_id": project[3],
                "project_manager_id": project[4],
                "status": project[5],
                "priority": project[6],
                "start_date": parse_date(project[7]),
                "end_date": parse_date(project[8]),
                "total_budget": project[9],
                "currency": project[10],
                "tags": project[11],
                "created_at": parse_datetime(project[12]),
                "updated_at": parse_datetime(project[13]),
            },
        )
    session.commit()
    logger.info(f"Seeded {len(PROJECTS_DATA)} projects")


def seed_project_team_members(session: Session) -> None:
    """Seed project_team_members table."""
    result = session.execute(text("SELECT COUNT(*) FROM project_team_members"))
    count = result.scalar()
    if count > 0:
        logger.info(
            f"Project team members table already has {count} records, skipping seed"
        )
        return

    logger.info("Seeding project_team_members table...")
    for ptm in PROJECT_TEAM_MEMBERS_DATA:
        session.execute(
            text("""
            INSERT INTO project_team_members (project_id, user_id)
            VALUES (:project_id, :user_id)
        """),
            {"project_id": ptm[0], "user_id": ptm[1]},
        )
    session.commit()
    logger.info(f"Seeded {len(PROJECT_TEAM_MEMBERS_DATA)} project team members")


def seed_milestones(session: Session) -> None:
    """Seed milestones table."""
    result = session.execute(text("SELECT COUNT(*) FROM milestones"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Milestones table already has {count} records, skipping seed")
        return

    logger.info("Seeding milestones table...")
    for milestone in MILESTONES_DATA:
        session.execute(
            text("""
            INSERT INTO milestones (id, project_id, title, description, due_date, status, "order")
            VALUES (:id, :project_id, :title, :description, :due_date, :status, :order)
        """),
            {
                "id": milestone[0],
                "project_id": milestone[1],
                "title": milestone[2],
                "description": milestone[3],
                "due_date": parse_date(milestone[4]),
                "status": milestone[5],
                "order": milestone[6],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(MILESTONES_DATA)} milestones")


def seed_tasks(session: Session) -> None:
    """Seed tasks table."""
    result = session.execute(text("SELECT COUNT(*) FROM tasks"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Tasks table already has {count} records, skipping seed")
        return

    logger.info("Seeding tasks table...")
    for task in TASKS_DATA:
        session.execute(
            text("""
            INSERT INTO tasks (id, project_id, milestone_id, title, description, assigned_to, status, priority, estimated_hours, logged_hours, due_date, tags, completed_at)
            VALUES (:id, :project_id, :milestone_id, :title, :description, :assigned_to, :status, :priority, :estimated_hours, :logged_hours, :due_date, :tags, :completed_at)
        """),
            {
                "id": task[0],
                "project_id": task[1],
                "milestone_id": task[2],
                "title": task[3],
                "description": task[4],
                "assigned_to": task[5],
                "status": task[6],
                "priority": task[7],
                "estimated_hours": task[8],
                "logged_hours": task[9],
                "due_date": parse_date(task[10]),
                "tags": task[11],
                "completed_at": parse_datetime(task[12])
                if len(task) > 12 and task[12]
                else None,
            },
        )
    session.commit()
    logger.info(f"Seeded {len(TASKS_DATA)} tasks")


def seed_timesheet_entries(session: Session) -> None:
    """Seed timesheet_entries table."""
    result = session.execute(text("SELECT COUNT(*) FROM timesheet_entries"))
    count = result.scalar()
    if count > 0:
        logger.info(
            f"Timesheet entries table already has {count} records, skipping seed"
        )
        return

    logger.info("Seeding timesheet_entries table...")
    for entry in TIMESHEET_ENTRIES_DATA:
        session.execute(
            text("""
            INSERT INTO timesheet_entries (id, user_id, task_id, project_id, date, hours, description, billable, status, approved_by, submitted_at, rejected_reason)
            VALUES (:id, :user_id, :task_id, :project_id, :date, :hours, :description, :billable, :status, :approved_by, :submitted_at, :rejected_reason)
        """),
            {
                "id": entry[0],
                "user_id": entry[1],
                "task_id": entry[2],
                "project_id": entry[3],
                "date": parse_date(entry[4]),
                "hours": entry[5],
                "description": entry[6],
                "billable": entry[7],
                "status": entry[8],
                "approved_by": entry[9],
                "submitted_at": parse_datetime(entry[10]) if entry[10] else None,
                "rejected_reason": entry[11],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(TIMESHEET_ENTRIES_DATA)} timesheet entries")


def seed_budget_requests(session: Session) -> None:
    """Seed budget_requests table."""
    result = session.execute(text("SELECT COUNT(*) FROM budget_requests"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Budget requests table already has {count} records, skipping seed")
        return

    logger.info("Seeding budget_requests table...")
    for budget in BUDGET_REQUESTS_DATA:
        session.execute(
            text("""
            INSERT INTO budget_requests (id, project_id, title, description, requested_by, status, total_amount, submitted_at, agency_approved_by, agency_approved_at, agency_rejection_notes, client_approved_by, client_approved_at, client_approval_notes, notes)
            VALUES (:id, :project_id, :title, :description, :requested_by, :status, :total_amount, :submitted_at, :agency_approved_by, :agency_approved_at, :agency_rejection_notes, :client_approved_by, :client_approved_at, :client_approval_notes, :notes)
        """),
            {
                "id": budget[0],
                "project_id": budget[1],
                "title": budget[2],
                "description": budget[3],
                "requested_by": budget[4],
                "status": budget[5],
                "total_amount": budget[6],
                "submitted_at": parse_datetime(budget[7]),
                "agency_approved_by": budget[8],
                "agency_approved_at": parse_datetime(budget[9]) if budget[9] else None,
                "agency_rejection_notes": budget[10],
                "client_approved_by": budget[11],
                "client_approved_at": parse_datetime(budget[12])
                if budget[12]
                else None,
                "client_approval_notes": budget[13],
                "notes": budget[14],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(BUDGET_REQUESTS_DATA)} budget requests")


def seed_budget_line_items(session: Session) -> None:
    """Seed budget_line_items table."""
    result = session.execute(text("SELECT COUNT(*) FROM budget_line_items"))
    count = result.scalar()
    if count > 0:
        logger.info(
            f"Budget line items table already has {count} records, skipping seed"
        )
        return

    logger.info("Seeding budget_line_items table...")
    for item in BUDGET_LINE_ITEMS_DATA:
        session.execute(
            text("""
            INSERT INTO budget_line_items (id, budget_id, description, category, quantity, unit_cost, total)
            VALUES (:id, :budget_id, :description, :category, :quantity, :unit_cost, :total)
        """),
            {
                "id": item[0],
                "budget_id": item[1],
                "description": item[2],
                "category": item[3],
                "quantity": item[4],
                "unit_cost": item[5],
                "total": item[6],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(BUDGET_LINE_ITEMS_DATA)} budget line items")


def seed_expenses(session: Session) -> None:
    """Seed expenses table."""
    result = session.execute(text("SELECT COUNT(*) FROM expenses"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Expenses table already has {count} records, skipping seed")
        return

    logger.info("Seeding expenses table...")
    for expense in EXPENSES_DATA:
        session.execute(
            text("""
            INSERT INTO expenses (id, project_id, title, category, amount, date, recorded_by, status, notes)
            VALUES (:id, :project_id, :title, :category, :amount, :date, :recorded_by, :status, :notes)
        """),
            {
                "id": expense[0],
                "project_id": expense[1],
                "title": expense[2],
                "category": expense[3],
                "amount": expense[4],
                "date": parse_date(expense[5]),
                "recorded_by": expense[6],
                "status": expense[7],
                "notes": expense[8],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(EXPENSES_DATA)} expenses")


def seed_briefs(session: Session) -> None:
    """Seed briefs table."""
    result = session.execute(text("SELECT COUNT(*) FROM briefs"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Briefs table already has {count} records, skipping seed")
        return

    logger.info("Seeding briefs table...")
    for brief in BRIEFS_DATA:
        session.execute(
            text("""
            INSERT INTO briefs (id, project_id, current_version, status, submitted_by, submitted_at, approved_by, approved_at, approval_deadline, review_deadline, created_at, updated_at)
            VALUES (:id, :project_id, :current_version, :status, :submitted_by, :submitted_at, :approved_by, :approved_at, :approval_deadline, :review_deadline, :created_at, :updated_at)
        """),
            {
                "id": brief[0],
                "project_id": brief[1],
                "current_version": brief[2],
                "status": brief[3],
                "submitted_by": brief[4],
                "submitted_at": parse_datetime(brief[5]) if brief[5] else None,
                "approved_by": brief[6],
                "approved_at": parse_datetime(brief[7]) if brief[7] else None,
                "approval_deadline": parse_date(brief[8]) if brief[8] else None,
                "review_deadline": parse_date(brief[9]) if brief[9] else None,
                "created_at": parse_datetime(brief[10]),
                "updated_at": parse_datetime(brief[11]),
            },
        )
    session.commit()
    logger.info(f"Seeded {len(BRIEFS_DATA)} briefs")


def seed_brief_versions(session: Session) -> None:
    """Seed brief_versions table."""
    result = session.execute(text("SELECT COUNT(*) FROM brief_versions"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Brief versions table already has {count} records, skipping seed")
        return

    logger.info("Seeding brief_versions table...")
    for version in BRIEF_VERSIONS_DATA:
        session.execute(
            text("""
            INSERT INTO brief_versions (id, brief_id, version, content, objectives, target_audience, deliverables, brand_guidelines, messaging, channels, special_instructions, timeline, budget_notes, updated_by, updated_at, change_note)
            VALUES (:id, :brief_id, :version, :content, :objectives, :target_audience, :deliverables, :brand_guidelines, :messaging, :channels, :special_instructions, :timeline, :budget_notes, :updated_by, :updated_at, :change_note)
        """),
            {
                "id": version[0],
                "brief_id": version[1],
                "version": version[2],
                "content": version[3],
                "objectives": version[4],
                "target_audience": version[5],
                "deliverables": version[6],
                "brand_guidelines": version[7],
                "messaging": version[8],
                "channels": version[9],
                "special_instructions": version[10],
                "timeline": version[11],
                "budget_notes": version[12],
                "updated_by": version[13],
                "updated_at": parse_datetime(version[14]),
                "change_note": version[15],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(BRIEF_VERSIONS_DATA)} brief versions")


def seed_brief_attachments(session: Session) -> None:
    """Seed brief_attachments table."""
    result = session.execute(text("SELECT COUNT(*) FROM brief_attachments"))
    count = result.scalar()
    if count > 0:
        logger.info(
            f"Brief attachments table already has {count} records, skipping seed"
        )
        return

    logger.info("Seeding brief_attachments table...")
    for attachment in BRIEF_ATTACHMENTS_DATA:
        session.execute(
            text("""
            INSERT INTO brief_attachments (id, version_id, name, type, source, url, uploaded_by, uploaded_at, note)
            VALUES (:id, :version_id, :name, :type, :source, :url, :uploaded_by, :uploaded_at, :note)
        """),
            {
                "id": attachment[0],
                "version_id": attachment[1],
                "name": attachment[2],
                "type": attachment[3],
                "source": attachment[4],
                "url": attachment[5],
                "uploaded_by": attachment[6],
                "uploaded_at": parse_datetime(attachment[7]),
                "note": attachment[8],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(BRIEF_ATTACHMENTS_DATA)} brief attachments")


def seed_deliverables(session: Session) -> None:
    """Seed deliverables table."""
    result = session.execute(text("SELECT COUNT(*) FROM deliverables"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Deliverables table already has {count} records, skipping seed")
        return

    logger.info("Seeding deliverables table...")
    for deliverable in DELIVERABLES_DATA:
        session.execute(
            text("""
            INSERT INTO deliverables (id, project_id, milestone_id, task_id, title, description, assigned_to, status, current_version, approved_by, approved_at)
            VALUES (:id, :project_id, :milestone_id, :task_id, :title, :description, :assigned_to, :status, :current_version, :approved_by, :approved_at)
        """),
            {
                "id": deliverable[0],
                "project_id": deliverable[1],
                "milestone_id": deliverable[2],
                "task_id": deliverable[3],
                "title": deliverable[4],
                "description": deliverable[5],
                "assigned_to": deliverable[6],
                "status": deliverable[7],
                "current_version": deliverable[8],
                "approved_by": deliverable[9],
                "approved_at": parse_datetime(deliverable[10])
                if deliverable[10]
                else None,
            },
        )
    session.commit()
    logger.info(f"Seeded {len(DELIVERABLES_DATA)} deliverables")


def seed_deliverable_versions(session: Session) -> None:
    """Seed deliverable_versions table."""
    result = session.execute(text("SELECT COUNT(*) FROM deliverable_versions"))
    count = result.scalar()
    if count > 0:
        logger.info(
            f"Deliverable versions table already has {count} records, skipping seed"
        )
        return

    logger.info("Seeding deliverable_versions table...")
    for version in DELIVERABLE_VERSIONS_DATA:
        session.execute(
            text("""
            INSERT INTO deliverable_versions (id, deliverable_id, version, uploaded_by, uploaded_at, note, file_url, agency_approval_status, agency_approved_by, agency_approved_at, client_approval_status, client_approved_by, client_approved_at)
            VALUES (:id, :deliverable_id, :version, :uploaded_by, :uploaded_at, :note, :file_url, :agency_approval_status, :agency_approved_by, :agency_approved_at, :client_approval_status, :client_approved_by, :client_approved_at)
        """),
            {
                "id": version[0],
                "deliverable_id": version[1],
                "version": version[2],
                "uploaded_by": version[3],
                "uploaded_at": parse_datetime(version[4]),
                "note": version[5],
                "file_url": version[6],
                "agency_approval_status": version[7],
                "agency_approved_by": version[8],
                "agency_approved_at": parse_datetime(version[9])
                if version[9]
                else None,
                "client_approval_status": version[10],
                "client_approved_by": version[11],
                "client_approved_at": parse_datetime(version[12])
                if version[12]
                else None,
            },
        )
    session.commit()
    logger.info(f"Seeded {len(DELIVERABLE_VERSIONS_DATA)} deliverable versions")


def seed_comments(session: Session) -> None:
    """Seed comments table."""
    result = session.execute(text("SELECT COUNT(*) FROM comments"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Comments table already has {count} records, skipping seed")
        return

    logger.info("Seeding comments table...")
    for comment in COMMENTS_DATA:
        session.execute(
            text("""
            INSERT INTO comments (id, task_id, project_id, deliverable_id, deliverable_version, user_id, content, created_at, parent_id)
            VALUES (:id, :task_id, :project_id, :deliverable_id, :deliverable_version, :user_id, :content, :created_at, :parent_id)
        """),
            {
                "id": comment[0],
                "task_id": comment[1],
                "project_id": comment[2],
                "deliverable_id": comment[3],
                "deliverable_version": comment[4],
                "user_id": comment[5],
                "content": comment[6],
                "created_at": parse_datetime(comment[7]),
                "parent_id": comment[8],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(COMMENTS_DATA)} comments")


def seed_notifications(session: Session) -> None:
    """Seed notifications table."""
    result = session.execute(text("SELECT COUNT(*) FROM notifications"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Notifications table already has {count} records, skipping seed")
        return

    logger.info("Seeding notifications table...")
    for notification in NOTIFICATIONS_DATA:
        session.execute(
            text("""
            INSERT INTO notifications (id, user_id, type, title, message, severity, read, created_at, link)
            VALUES (:id, :user_id, :type, :title, :message, :severity, :read, :created_at, :link)
        """),
            {
                "id": notification[0],
                "user_id": notification[1],
                "type": notification[2],
                "title": notification[3],
                "message": notification[4],
                "severity": notification[5],
                "read": notification[6],
                "created_at": parse_datetime(notification[7]),
                "link": notification[8],
            },
        )
    session.commit()
    logger.info(f"Seeded {len(NOTIFICATIONS_DATA)} notifications")


def seed_activity_log(session: Session) -> None:
    """Seed activity_log table."""
    result = session.execute(text("SELECT COUNT(*) FROM activity_log"))
    count = result.scalar()
    if count > 0:
        logger.info(f"Activity log table already has {count} records, skipping seed")
        return

    logger.info("Seeding activity_log table...")
    for activity in ACTIVITY_LOG_DATA:
        session.execute(
            text("""
            INSERT INTO activity_log (id, project_id, user_id, type, description, metadata, timestamp)
            VALUES (:id, :project_id, :user_id, :type, :description, CAST(:metadata AS jsonb), :timestamp)
        """),
            {
                "id": activity[0],
                "project_id": activity[1],
                "user_id": activity[2],
                "type": activity[3],
                "description": activity[4],
                "metadata": activity[5],
                "timestamp": parse_datetime(activity[6]),
            },
        )
    session.commit()
    logger.info(f"Seeded {len(ACTIVITY_LOG_DATA)} activity log entries")


def seed_database(session: Session) -> None:
    """
    Main seed function that seeds all tables in the correct order.
    Tables are seeded in dependency order (parents before children).
    """
    logger.info("Starting database seeding...")

    # Apply migrations for existing databases
    logger.info("Applying schema migrations...")
    try:
        session.execute(
            text("ALTER TABLE tasks ADD COLUMN IF NOT EXISTS completed_at TIMESTAMP")
        )
        session.commit()
        logger.info("Added completed_at column to tasks table")
    except Exception as e:
        session.rollback()
        logger.info(f"completed_at column may already exist: {e}")

    # Seed in dependency order
    seed_users(session)
    seed_clients(session)
    seed_projects(session)
    seed_project_team_members(session)
    seed_milestones(session)
    seed_tasks(session)
    seed_timesheet_entries(session)
    seed_budget_requests(session)
    seed_budget_line_items(session)
    seed_expenses(session)
    seed_briefs(session)
    seed_brief_versions(session)
    seed_brief_attachments(session)
    seed_deliverables(session)
    seed_deliverable_versions(session)
    seed_comments(session)
    seed_notifications(session)
    seed_activity_log(session)

    logger.info("Database seeding completed successfully!")
