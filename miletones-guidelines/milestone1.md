# Software Engineering Project

# Milestone -

## Team Name - ISOMETRIC

```
Team Code - JAN2026-Team-
```
```
Team Members -
Vansh Bordia | Scrum Master & Product Manager
Ritik Yadav | Frontend Developer & Code Reviewer
Manish Jat | Tester & Backend Developer
Anmol Kansal | Backend Developer & Tester
```

## INDEX

- Business Type Selected..............................................................................................................
- User Identification.......................................................................................................................
   - Primary Users..........................................................................................................................
      - 1. Project Manager.............................................................................................................
      - 2. Delivery Team Member..................................................................................................
   - Secondary Users.....................................................................................................................
      - 3. Agency Owner...............................................................................................................
      - 4. Operations & Administration Staff..................................................................................
   - Tertiary Users...........................................................................................................................
      - 5. Client..............................................................................................................................
- User Research Interviews...........................................................................................................
   - Interview Methodology.............................................................................................................
   - Interview Findings and Pain Points..........................................................................................
      - Primary User 1: Project Manager.......................................................................................
      - Primary User 2: Delivery Team Member............................................................................
      - Secondary User 1: Agency Owner.....................................................................................
      - Secondary User 2: Operations & Finance Administrator...................................................
      - Tertiary User: Client...........................................................................................................
- User Stories..................................................................................................................................
   - EPIC 1: Project and Scope Governance.................................................................................
      - Story 1.1 - Structured Project Creation..............................................................................
      - Story 1.2 - Project Retrieval and Filtering..........................................................................
      - Story 1.3 - Automated Milestone Status Tracking..............................................................
      - Story 1.4 - Centralized Project Brief Documentation.........................................................
      - Story 1.5 - Client Approval with Immutable Record...........................................................
      - Story 1.6 - Task Creation Restricted to Approved Scope...................................................
   - EPIC 2: Operational Execution and Delivery Control..............................................................
      - Story 2.1 - Effort Estimation and Capacity Monitoring.......................................................
      - Story 2.2 - Sequential Deliverable Versioning....................................................................
      - Story 2.3 - Version-Specific Comment Association............................................................
   - EPIC 3: Financial and Data Governance.................................................................................
      - Story 3.1 - Controlled Expense Authorization....................................................................
      - Story 3.2 - Real-Time Budget Utilization Monitoring..........................................................
      - Story 3.3 - Client Data Isolation.........................................................................................
- Requirements Traceability Matrix..............................................................................................
- AI Usage.....................................................................................................................................


## Business Type Selected..............................................................................................................

Professional Services Firm - Creative Marketing Agency (23 employees)

This agency provides services such as:

```
● Brand identity development
● Social media campaigns
● Advertising creatives
● Video production
● Website design and development
● Digital campaign execution
```
The agency handles multiple client projects simultaneously and relies on coordinated teamwork,
approvals, budgeting, and deliverable tracking.

## User Identification.......................................................................................................................

### Primary Users..........................................................................................................................

#### 1. Project Manager.............................................................................................................

**Role Description:** Responsible for onboarding client projects, converting client discussions into
actionable scope, assigning work to team members, tracking milestones and deadlines,
ensuring deliverables are approved, monitoring workload distribution, and preventing scope
creep.
**System Usage** : Daily

#### 2. Delivery Team Member..................................................................................................

**Role Description:** Executes assigned creative or technical tasks, uploads deliverables,
responds to feedback, revises work based on approved scope, logs work hours, and maintains
quality and version discipline.
**System Usage** : Daily


### Secondary Users.....................................................................................................................

#### 3. Agency Owner...............................................................................................................

**Role Description:** Monitors profitability, approves high-value expenses, tracks project margins,
ensures operational efficiency, and reviews financial performance. Works with sales & getting
more clients.
**System Usage** : Weekly

#### 4. Operations & Administration Staff..................................................................................

**Role Description:** Records expenses, processes internal procurement requests, tracks payroll
hours, maintains budget records per project, and maintains compliance documentation.
**System Usage** : Weekly / Monthly

### Tertiary Users...........................................................................................................................

#### 5. Client..............................................................................................................................

**Role Description:** Provides requirements, approves scope, reviews deliverables, and approves
or rejects revisions.
**System Usage** : Occasional

## User Research Interviews...........................................................................................................

### Interview Methodology.............................................................................................................

Semi-structured interviews were conducted with representatives from each user category to
identify pain points in their current workflow. The interviews focused on understanding
day-to-day challenges rather than suggesting specific features.

Links to the interview folder: Interviews
https://drive.google.com/drive/folders/1DU-Y8g6t73Ch3_V5LY-drlsDvqHU8B5A?usp=sharing


### Interview Findings and Pain Points..........................................................................................

#### Primary User 1: Project Manager.......................................................................................

**Pain Points Identified:**

1. **Incomplete Project Setup:** Projects often get created with missing information because
    there is no structured process to ensure all details are captured upfront. This leads to
    confusion later when team members lack essential context.
2. **Difficulty Finding Projects:** With multiple active projects running simultaneously,
    searching for specific projects becomes time-consuming. The current system requires
    scrolling through long spreadsheets without efficient filtering options.
3. **Missed Milestone Deadlines:** Without automated status indicators, milestone deadlines
    are sometimes overlooked until it is too late. Manual tracking is error-prone and
    consumes significant time.
4. **Work Beginning Before Scope Approval:** Team members sometimes start working on
    tasks before the client has formally approved the scope, leading to wasted effort when
    requirements change.
5. **Unbalanced Workload Distribution:** Without visibility into team members' existing
    workload, some get overloaded while others have capacity, causing burnout and project
    delays.

#### Primary User 2: Delivery Team Member............................................................................

**Pain Points Identified:**

1. **Version Confusion:** When multiple versions of a deliverable exist, team members often
    struggle to identify which version is the latest, leading to work being done on outdated
    files.
2. **Feedback Misalignment:** Comments and feedback are often not clearly linked to
    specific versions, causing confusion about which iteration the feedback applies to. This
    results in implementing changes on wrong file versions.
3. **Lost Client Inputs:** Client communications arrive through multiple channels (emails,
    messages, calls) and important requirements sometimes get lost or overlooked because
    there is no centralized location to store them.


#### Secondary User 1: Agency Owner.....................................................................................

**Pain Points Identified:**

1. **Delayed Budget Visibility:** Financial status updates are not available in real-time. By
    the time budget overruns are discovered, it is often too late to take corrective action.
2. **Uncontrolled Expenses:** Expenses are sometimes recorded without proper approval,
    leading to budget discrepancies and difficulty in tracking actual project costs.

#### Secondary User 2: Operations & Finance Administrator...................................................

**Pain Points Identified:**

1. **Lack of Expense Accountability:** Expenses get recorded directly without going through
    an approval process, making it difficult to verify authenticity and maintain accurate
    financial records.
2. **Manual Budget Tracking:** Calculating budget utilization requires manual effort, is prone
    to errors, and does not reflect real-time project spending.

#### Tertiary User: Client...........................................................................................................

**Pain Points Identified:**

1. **Scope Changes Without Notification:** After approving a project brief, changes are
    sometimes made without their knowledge or consent, leading to deliverables that do not
    match expectations.
2. **No Clear Approval Record:** There is no formal record of what was approved, making it
    difficult to reference agreed-upon scope when disputes arise.
3. **Exposure to Other Clients' Data:** Some systems allow clients to inadvertently see
    information about other clients' projects, raising privacy concerns.


## User Stories..................................................................................................................................

### EPIC 1: Project and Scope Governance.................................................................................

**Business Objective:** Establish structured, approved, and auditable lifecycle control for all client
projects from initiation through authorized task execution.

This epic ensures that no project work begins without validated setup and approved scope.

#### Story 1.1 - Structured Project Creation..............................................................................

As a **Project Manager** ,
**I Want** the system to require client name, project name, start date, deadline, budget, and work
type before allowing project creation, and to validate these fields upon submission,
**So That** 100% of the projects are stored with complete and verified information at the time of
creation and no incomplete project records exist in the system.

#### Story 1.2 - Project Retrieval and Filtering..........................................................................

As a **Project Manager** ,
**I Want** to filter projects by client name, status, date range, and work type with accurate results
returned under 5 seconds for up to 500 concurrent active projects,
**So That** I can reliably retrieve relevant projects without manual searching.

#### Story 1.3 - Automated Milestone Status Tracking..............................................................

As a **Project Manager** ,
**I Want** milestone statuses(“Draft”,“Completed”, “In Progress”,“Not Started”) to be automatically
determined based on current date and deadline comparison and recalculated at 12 AM
everyday and upon project access,
**So That** overdue or upcoming milestones are consistently identified without requiring manual
tracking.


#### Story 1.4 - Centralized Project Brief Documentation.........................................................

As a **Project Manager** ,
**I Want** all client inputs including documents, messages, images, audio files, and notes to be
stored within a structured project brief section categorized by predefined types,
**So That** 100% of project requirements are centrally documented and traceable throughout the
project lifecycle.

#### Story 1.5 - Client Approval with Immutable Record...........................................................

As a **Client** ,
**I Want** to approve a project brief and have the approved version time-stamped and locked from
modification unless a formal revision workflow is initiated and re-approved,
**So That** a verifiable and auditable scope agreement exists to prevent disputes and
unauthorized changes.

#### Story 1.6 - Task Creation Restricted to Approved Scope...................................................

As a **Project Manager** ,
**I Want** the system to prevent task creation for a project until the associated project brief has an
approved status,
**So That** no work begins on unapproved or undefined scope items.

### EPIC 2: Operational Execution and Delivery Control..............................................................

**Business Objective:**
Ensure structured task allocation, balanced workload distribution, and controlled deliverable
management during project execution.

#### Story 2.1 - Effort Estimation and Capacity Monitoring.......................................................

As a **Project Manager** ,
**I Want** each task to require an estimated effort in hours and for the system to calculate total
assigned hours per team member against their defined weekly capacity,


**So That** workload allocation exceeding 100% capacity triggers a visible overload warning
before assignment confirmation.

#### Story 2.2 - Sequential Deliverable Versioning....................................................................

As a **Delivery Team Member** ,
**I Want** each uploaded file within the same task to be automatically assigned an incremented
version number with timestamp and uploader identification,
**So That** the latest version can be deterministically identified and a complete historical record of
revisions is preserved.

#### Story 2.3 - Version-Specific Comment Association............................................................

As a **Delivery Team Member** ,
**I Want** all comments and feedback to be permanently linked to the specific deliverable version
on which they were made and prevented from being reassigned to other versions,
**So That** feedback is accurately implemented on the correct iteration and version confusion is
eliminated.

### EPIC 3: Financial and Data Governance.................................................................................

**Business Objective:** Ensure financial transparency, expense authorization control, and strict
client data isolation.

#### Story 3.1 - Controlled Expense Authorization....................................................................

As an **Operations Administrator** ,
**I Want** recorded expenses to require approval from an **Agency Owner** or designated approver
before being included in project budget calculations,
**So That** only authorized and verified expenses impact financial reporting and budget tracking.


#### Story 3.2 - Real-Time Budget Utilization Monitoring..........................................................

As an **Agency Owner** ,
**I Want** project budget utilization to be automatically calculated as a percentage based on
approved expenses and logged work hours and visibly flagged when utilization exceeds a
defined threshold,
**So That** corrective financial action can be taken before the project exceeds its allocated
budget.

#### Story 3.3 - Client Data Isolation.........................................................................................

As a **Client** ,
**I Want** system access to be restricted exclusively to projects assigned to my account and for
unauthorized access attempts to be denied and logged,
**So That** confidential information belonging to other clients remains protected at all times.

## Requirements Traceability Matrix..............................................................................................

```
User
Story ID
```
```
User Story Title Pain Point Addressed User Type
```
```
1.1 Structured Project
Creation
```
```
Projects created with missing or
incomplete information causing
confusion later
```
```
Project Manager
```
```
1.2 Project Retrieval and
Filtering
```
```
Difficulty locating projects due to
manual spreadsheet searching
```
```
Project Manager
```
```
1.3 Automated Milestone
Status Tracking
```
```
Missed milestone deadlines due to
manual tracking
```
```
Project Manager
```
```
1.4 Centralized Project Brief
Documentation
```
```
Client inputs scattered across
multiple channels leading to lost
requirements
```
```
Project Manager
```
```
1.5 Client Approval with
Immutable Record
```
```
No formal record of approved scope
causing disputes
```
```
Client
```
```
1.6 Task Creation Restricted
to Approved Scope
```
```
Work beginning before scope
approval resulting in wasted effort
```
```
Project Manager
```

```
User
Story ID
```
```
User Story Title Pain Point Addressed User Type
```
```
2.1 Effort Estimation and
Capacity Monitoring
```
```
Unbalanced workload distribution
and team overload
```
```
Project Manager
```
```
2.2 Sequential Deliverable
Versioning
```
```
Version confusion when multiple file
iterations exist
```
```
Delivery Team
Member
```
```
2.3 Version-Specific
Comment Association
```
```
Feedback misalignment across
different deliverable versions
```
```
Delivery Team
Member
```
```
3.1 Controlled Expense
Authorization
```
```
Expenses recorded without proper
approval leading to financial
discrepancies
```
```
Operations
Administrator
```
```
3.2 Real-Time Budget
Utilization Monitoring
```
```
Delayed visibility of budget overruns Agency Owner
```
```
3.3 Client Data Isolation Exposure to other clients’ data and
confidentiality concerns
```
```
Client
```
## AI Usage.....................................................................................................................................

No AI, LLM or other specific tools or services used. Recordings done via OBS / Camera &
documentation created manually.


