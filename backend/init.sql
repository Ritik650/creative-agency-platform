-- =============================================================================
-- Creative Marketing Agency Platform - Database Schema
-- =============================================================================
-- This script initializes all tables for the application.
-- Run automatically on first container start via docker-compose.

-- Enable UUID extension (optional, for future use)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================================================
-- Users Table
-- =============================================================================
CREATE TABLE users (
    id VARCHAR(20) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('agency_owner', 'ops_admin', 'project_manager', 'team_member', 'client')),
    weekly_capacity INTEGER NOT NULL DEFAULT 48,
    job_title VARCHAR(100),
    avatar VARCHAR(500)
);

COMMENT ON TABLE users IS 'All system users including internal staff and client portal users';
COMMENT ON COLUMN users.role IS 'agency_owner | ops_admin | project_manager | team_member | client';
COMMENT ON COLUMN users.weekly_capacity IS 'Hours per week';
COMMENT ON COLUMN users.job_title IS 'Only for team_member role';

-- =============================================================================
-- Clients Table
-- =============================================================================
CREATE TABLE clients (
    id VARCHAR(20) PRIMARY KEY,
    user_id VARCHAR(20) REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    industry VARCHAR(100) NOT NULL,
    contact_name VARCHAR(255) NOT NULL,
    contact_email VARCHAR(255) NOT NULL,
    contact_phone VARCHAR(50) NOT NULL,
    address TEXT NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    since DATE NOT NULL
);

COMMENT ON TABLE clients IS 'Client companies that the agency serves';
COMMENT ON COLUMN clients.user_id IS 'Links to a client-role user for portal access';
COMMENT ON COLUMN clients.name IS 'Company name';
COMMENT ON COLUMN clients.status IS 'active | inactive';
COMMENT ON COLUMN clients.since IS 'Client since date';

-- =============================================================================
-- Projects Table
-- =============================================================================
CREATE TABLE projects (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    client_id VARCHAR(20) NOT NULL REFERENCES clients(id),
    project_manager_id VARCHAR(20) NOT NULL REFERENCES users(id),
    status VARCHAR(20) NOT NULL DEFAULT 'planning' CHECK (status IN ('planning', 'in_progress', 'review', 'on_hold', 'completed', 'cancelled')),
    priority VARCHAR(10) NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_budget DECIMAL(15,2) NOT NULL DEFAULT 0,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    tags TEXT[] NOT NULL DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE projects IS 'Client projects managed by the agency';
COMMENT ON COLUMN projects.status IS 'planning | in_progress | review | on_hold | completed | cancelled';
COMMENT ON COLUMN projects.priority IS 'low | medium | high | urgent';
COMMENT ON COLUMN projects.total_budget IS 'In INR';

-- =============================================================================
-- Project Team Members Table (Junction)
-- =============================================================================
CREATE TABLE project_team_members (
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    user_id VARCHAR(20) NOT NULL REFERENCES users(id),
    PRIMARY KEY (project_id, user_id)
);

COMMENT ON TABLE project_team_members IS 'Junction table for project <-> team member assignments';

-- =============================================================================
-- Milestones Table
-- =============================================================================
CREATE TABLE milestones (
    id VARCHAR(20) PRIMARY KEY,
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    due_date DATE NOT NULL,
    status VARCHAR(15) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'completed', 'overdue')),
    "order" INTEGER NOT NULL
);

COMMENT ON TABLE milestones IS 'Major phases/checkpoints within a project';
COMMENT ON COLUMN milestones.status IS 'pending | in_progress | completed | overdue';
COMMENT ON COLUMN milestones.order IS 'Sequence within project';

-- ============================================================================= 
-- Tasks Table
-- =============================================================================
CREATE TABLE tasks (
    id VARCHAR(20) PRIMARY KEY,
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    milestone_id VARCHAR(20) NOT NULL REFERENCES milestones(id),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    assigned_to VARCHAR(20) NOT NULL REFERENCES users(id),
    status VARCHAR(15) NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'in_progress', 'in_review', 'done', 'blocked')),
    priority VARCHAR(10) NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    estimated_hours INTEGER NOT NULL DEFAULT 0,
    logged_hours INTEGER NOT NULL DEFAULT 0,
    due_date DATE NOT NULL,
    completed_at TIMESTAMP,
    tags TEXT[] NOT NULL DEFAULT '{}'
);

COMMENT ON TABLE tasks IS 'Work items assigned to team members with effort estimation';
COMMENT ON COLUMN tasks.status IS 'todo | in_progress | in_review | done | blocked';
COMMENT ON COLUMN tasks.priority IS 'low | medium | high | urgent';
COMMENT ON COLUMN tasks.completed_at IS 'Timestamp when task status was set to done';

-- =============================================================================
-- Timesheet Entries Table
-- =============================================================================
CREATE TABLE timesheet_entries (
    id VARCHAR(20) PRIMARY KEY,
    user_id VARCHAR(20) NOT NULL REFERENCES users(id),
    task_id VARCHAR(20) NOT NULL REFERENCES tasks(id),
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    date DATE NOT NULL,
    hours DECIMAL(4,1) NOT NULL,
    description TEXT NOT NULL,
    billable BOOLEAN NOT NULL DEFAULT true,
    status VARCHAR(10) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'submitted', 'approved', 'rejected')),
    approved_by VARCHAR(20) REFERENCES users(id),
    submitted_at TIMESTAMP,
    rejected_reason TEXT
);

COMMENT ON TABLE timesheet_entries IS 'Work hour logs against tasks for time tracking and billing';
COMMENT ON COLUMN timesheet_entries.hours IS 'Hours logged (e.g. 4.5)';
COMMENT ON COLUMN timesheet_entries.status IS 'draft | submitted | approved | rejected';
COMMENT ON COLUMN timesheet_entries.rejected_reason IS 'Set when status = rejected';

-- =============================================================================
-- Budget Requests Table
-- =============================================================================
CREATE TABLE budget_requests (
    id VARCHAR(20) PRIMARY KEY,
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    requested_by VARCHAR(20) NOT NULL REFERENCES users(id),
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('draft', 'pending', 'agency_approved', 'client_approved', 'approved', 'rejected', 'revised')),
    total_amount DECIMAL(15,2) NOT NULL DEFAULT 0,
    submitted_at TIMESTAMP NOT NULL DEFAULT NOW(),
    agency_approved_by VARCHAR(20) REFERENCES users(id),
    agency_approved_at TIMESTAMP,
    agency_rejection_notes TEXT,
    client_approved_by VARCHAR(20) REFERENCES users(id),
    client_approved_at TIMESTAMP,
    client_approval_notes TEXT,
    notes TEXT
);

COMMENT ON TABLE budget_requests IS 'Budget requests requiring dual approval (agency + client)';
COMMENT ON COLUMN budget_requests.status IS 'draft | pending | agency_approved | client_approved | approved | rejected | revised';
COMMENT ON COLUMN budget_requests.agency_approved_by IS '-> users.id (agency_owner or ops_admin)';
COMMENT ON COLUMN budget_requests.client_approved_by IS '-> users.id (client role)';

-- =============================================================================
-- Budget Line Items Table
-- =============================================================================
CREATE TABLE budget_line_items (
    id VARCHAR(20) PRIMARY KEY,
    budget_id VARCHAR(20) NOT NULL REFERENCES budget_requests(id),
    description VARCHAR(255) NOT NULL,
    category VARCHAR(20) NOT NULL CHECK (category IN ('design', 'development', 'production', 'strategy', 'materials', 'software', 'other')),
    quantity DECIMAL(10,2) NOT NULL DEFAULT 1,
    unit_cost DECIMAL(15,2) NOT NULL DEFAULT 0,
    total DECIMAL(15,2) NOT NULL DEFAULT 0
);

COMMENT ON TABLE budget_line_items IS 'Itemized breakdown of a budget request';
COMMENT ON COLUMN budget_line_items.category IS 'design | development | production | strategy | materials | software | other';
COMMENT ON COLUMN budget_line_items.total IS 'Auto-calculated: quantity * unit_cost';

-- =============================================================================
-- Expenses Table
-- =============================================================================
CREATE TABLE expenses (
    id VARCHAR(20) PRIMARY KEY,
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    title VARCHAR(255) NOT NULL,
    category VARCHAR(20) NOT NULL CHECK (category IN ('design', 'development', 'production', 'strategy', 'materials', 'software', 'travel', 'other')),
    amount DECIMAL(15,2) NOT NULL,
    date DATE NOT NULL,
    recorded_by VARCHAR(20) NOT NULL REFERENCES users(id),
    status VARCHAR(10) NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted', 'verified', 'disputed')),
    notes TEXT
);

COMMENT ON TABLE expenses IS 'Individual expense records tracked against projects';
COMMENT ON COLUMN expenses.category IS 'design | development | production | strategy | materials | software | travel | other';
COMMENT ON COLUMN expenses.status IS 'submitted | verified | disputed';

-- =============================================================================
-- Briefs Table
-- =============================================================================
CREATE TABLE briefs (
    id VARCHAR(20) PRIMARY KEY,
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    current_version INTEGER NOT NULL DEFAULT 1,
    status VARCHAR(20) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'pending_approval', 'approved', 'revision_requested', 'rejected')),
    submitted_by VARCHAR(20) REFERENCES users(id),
    submitted_at TIMESTAMP,
    approved_by VARCHAR(20) REFERENCES users(id),
    approved_at TIMESTAMP,
    approval_deadline DATE,
    review_deadline DATE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE briefs IS 'Structured project scope document capturing client requirements';
COMMENT ON COLUMN briefs.project_id IS '-> projects.id (one brief per project)';
COMMENT ON COLUMN briefs.status IS 'draft | pending_approval | approved | revision_requested | rejected';
COMMENT ON COLUMN briefs.approved_by IS '-> users.id (client role)';

-- =============================================================================
-- Brief Versions Table
-- =============================================================================
CREATE TABLE brief_versions (
    id VARCHAR(20) PRIMARY KEY,
    brief_id VARCHAR(20) NOT NULL REFERENCES briefs(id),
    version INTEGER NOT NULL,
    content TEXT NOT NULL,
    objectives TEXT NOT NULL,
    target_audience TEXT NOT NULL,
    deliverables TEXT[] NOT NULL DEFAULT '{}',
    brand_guidelines TEXT NOT NULL,
    messaging TEXT NOT NULL,
    channels TEXT[] NOT NULL DEFAULT '{}',
    special_instructions TEXT NOT NULL,
    timeline TEXT NOT NULL,
    budget_notes TEXT NOT NULL,
    updated_by VARCHAR(20) NOT NULL REFERENCES users(id),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    change_note TEXT NOT NULL,
    UNIQUE (brief_id, version)
);

COMMENT ON TABLE brief_versions IS 'Versioned snapshots of brief content - approved versions are immutable';
COMMENT ON COLUMN brief_versions.version IS 'Version number (1, 2, 3...)';
COMMENT ON COLUMN brief_versions.change_note IS 'What changed in this version';

-- =============================================================================
-- Brief Attachments Table
-- =============================================================================
CREATE TABLE brief_attachments (
    id VARCHAR(20) PRIMARY KEY,
    version_id VARCHAR(20) NOT NULL REFERENCES brief_versions(id),
    name VARCHAR(255) NOT NULL,
    type VARCHAR(20) NOT NULL CHECK (type IN ('document', 'image', 'audio', 'video', 'file')),
    source VARCHAR(20) NOT NULL CHECK (source IN ('email', 'call', 'message', 'meeting', 'direct', 'other')),
    url VARCHAR(500) NOT NULL,
    uploaded_by VARCHAR(20) NOT NULL REFERENCES users(id),
    uploaded_at TIMESTAMP NOT NULL DEFAULT NOW(),
    note TEXT NOT NULL
);

COMMENT ON TABLE brief_attachments IS 'Files attached to a brief version (documents, images, audio, etc.)';
COMMENT ON COLUMN brief_attachments.name IS 'File name';
COMMENT ON COLUMN brief_attachments.type IS 'document | image | audio | video | file';
COMMENT ON COLUMN brief_attachments.source IS 'email | call | message | meeting | direct | other';

-- =============================================================================
-- Deliverables Table
-- =============================================================================
CREATE TABLE deliverables (
    id VARCHAR(20) PRIMARY KEY,
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    milestone_id VARCHAR(20) NOT NULL REFERENCES milestones(id),
    task_id VARCHAR(20) NOT NULL REFERENCES tasks(id),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    assigned_to VARCHAR(20) NOT NULL REFERENCES users(id),
    status VARCHAR(20) NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'in_review', 'approved', 'revision_requested')),
    current_version VARCHAR(10) NOT NULL DEFAULT '0',
    approved_by VARCHAR(20) REFERENCES users(id),
    approved_at TIMESTAMP
);

COMMENT ON TABLE deliverables IS 'Creative outputs (design files, videos, documents) with version tracking';
COMMENT ON COLUMN deliverables.status IS 'in_progress | in_review | approved | revision_requested';
COMMENT ON COLUMN deliverables.current_version IS 'Latest approved version string';

-- =============================================================================
-- Deliverable Versions Table
-- =============================================================================
CREATE TABLE deliverable_versions (
    id VARCHAR(20) PRIMARY KEY,
    deliverable_id VARCHAR(20) NOT NULL REFERENCES deliverables(id),
    version VARCHAR(10) NOT NULL,
    uploaded_by VARCHAR(20) NOT NULL REFERENCES users(id),
    uploaded_at TIMESTAMP NOT NULL DEFAULT NOW(),
    note TEXT NOT NULL,
    file_url VARCHAR(500) NOT NULL,
    agency_approval_status VARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (agency_approval_status IN ('pending', 'approved')),
    agency_approved_by VARCHAR(20) REFERENCES users(id),
    agency_approved_at TIMESTAMP,
    client_approval_status VARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (client_approval_status IN ('pending', 'approved')),
    client_approved_by VARCHAR(20) REFERENCES users(id),
    client_approved_at TIMESTAMP,
    UNIQUE (deliverable_id, version)
);

COMMENT ON TABLE deliverable_versions IS 'Each uploaded version with dual-approval status (agency + client)';
COMMENT ON COLUMN deliverable_versions.version IS 'Version string like "1.0", "2.0"';
COMMENT ON COLUMN deliverable_versions.note IS 'What was submitted in this version';
COMMENT ON COLUMN deliverable_versions.agency_approval_status IS 'pending | approved';
COMMENT ON COLUMN deliverable_versions.client_approval_status IS 'pending | approved';

-- =============================================================================
-- Comments Table
-- =============================================================================
CREATE TABLE comments (
    id VARCHAR(20) PRIMARY KEY,
    task_id VARCHAR(20) REFERENCES tasks(id),
    project_id VARCHAR(20) REFERENCES projects(id),
    deliverable_id VARCHAR(20) REFERENCES deliverables(id),
    deliverable_version VARCHAR(10),
    user_id VARCHAR(20) NOT NULL REFERENCES users(id),
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    parent_id VARCHAR(20) REFERENCES comments(id)
);

COMMENT ON TABLE comments IS 'Threaded comments on tasks, projects, and deliverable versions';
COMMENT ON COLUMN comments.task_id IS '-> tasks.id (for task comments)';
COMMENT ON COLUMN comments.project_id IS '-> projects.id (for project-level comments)';
COMMENT ON COLUMN comments.deliverable_id IS '-> deliverables.id (for deliverable comments)';
COMMENT ON COLUMN comments.deliverable_version IS 'Links comment to specific deliverable version';
COMMENT ON COLUMN comments.parent_id IS '-> comments.id (for threaded replies)';

-- =============================================================================
-- Notifications Table
-- =============================================================================
CREATE TABLE notifications (
    id VARCHAR(20) PRIMARY KEY,
    user_id VARCHAR(20) NOT NULL REFERENCES users(id),
    type VARCHAR(25) NOT NULL CHECK (type IN ('milestone_deadline', 'budget_threshold', 'timesheet_pending', 'task_assigned', 'brief_pending_approval', 'expense_recorded', 'deliverable_submitted', 'overload_warning')),
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    severity VARCHAR(10) NOT NULL DEFAULT 'info' CHECK (severity IN ('info', 'warning', 'urgent')),
    read BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    link VARCHAR(500)
);

COMMENT ON TABLE notifications IS 'User notifications for deadlines, approvals, assignments, and alerts';
COMMENT ON COLUMN notifications.type IS 'milestone_deadline | budget_threshold | timesheet_pending | task_assigned | brief_pending_approval | expense_recorded | deliverable_submitted | overload_warning';
COMMENT ON COLUMN notifications.severity IS 'info | warning | urgent';
COMMENT ON COLUMN notifications.link IS 'Route to navigate to on click';

-- =============================================================================
-- Activity Log Table
-- =============================================================================
CREATE TABLE activity_log (
    id VARCHAR(20) PRIMARY KEY,
    project_id VARCHAR(20) NOT NULL REFERENCES projects(id),
    user_id VARCHAR(20) NOT NULL REFERENCES users(id),
    type VARCHAR(25) NOT NULL,
    description TEXT NOT NULL,
    metadata JSONB,
    timestamp TIMESTAMP NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE activity_log IS 'Audit trail of all significant project activities';
COMMENT ON COLUMN activity_log.type IS 'project_created | milestone_completed | task_status_changed | comment_added | budget_submitted | budget_approved | deliverable_submitted | etc.';
COMMENT ON COLUMN activity_log.metadata IS 'Optional key-value pairs (e.g. taskId, milestoneId)';

-- =============================================================================
-- Indexes for Performance
-- =============================================================================

-- Users
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

-- Clients
CREATE INDEX idx_clients_user_id ON clients(user_id);
CREATE INDEX idx_clients_status ON clients(status);

-- Projects
CREATE INDEX idx_projects_client_id ON projects(client_id);
CREATE INDEX idx_projects_project_manager_id ON projects(project_manager_id);
CREATE INDEX idx_projects_status ON projects(status);
CREATE INDEX idx_projects_dates ON projects(start_date, end_date);

-- Tasks
CREATE INDEX idx_tasks_project_id ON tasks(project_id);
CREATE INDEX idx_tasks_milestone_id ON tasks(milestone_id);
CREATE INDEX idx_tasks_assigned_to ON tasks(assigned_to);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_due_date ON tasks(due_date);

-- Timesheet Entries
CREATE INDEX idx_timesheet_entries_user_id ON timesheet_entries(user_id);
CREATE INDEX idx_timesheet_entries_task_id ON timesheet_entries(task_id);
CREATE INDEX idx_timesheet_entries_project_id ON timesheet_entries(project_id);
CREATE INDEX idx_timesheet_entries_date ON timesheet_entries(date);
CREATE INDEX idx_timesheet_entries_status ON timesheet_entries(status);

-- Budget Requests
CREATE INDEX idx_budget_requests_project_id ON budget_requests(project_id);
CREATE INDEX idx_budget_requests_requested_by ON budget_requests(requested_by);
CREATE INDEX idx_budget_requests_status ON budget_requests(status);

-- Budget Line Items
CREATE INDEX idx_budget_line_items_budget_id ON budget_line_items(budget_id);

-- Expenses
CREATE INDEX idx_expenses_project_id ON expenses(project_id);
CREATE INDEX idx_expenses_recorded_by ON expenses(recorded_by);
CREATE INDEX idx_expenses_date ON expenses(date);

-- Briefs
CREATE INDEX idx_briefs_project_id ON briefs(project_id);
CREATE INDEX idx_briefs_status ON briefs(status);

-- Brief Versions
CREATE INDEX idx_brief_versions_brief_id ON brief_versions(brief_id);

-- Brief Attachments
CREATE INDEX idx_brief_attachments_version_id ON brief_attachments(version_id);

-- Deliverables
CREATE INDEX idx_deliverables_project_id ON deliverables(project_id);
CREATE INDEX idx_deliverables_milestone_id ON deliverables(milestone_id);
CREATE INDEX idx_deliverables_task_id ON deliverables(task_id);
CREATE INDEX idx_deliverables_assigned_to ON deliverables(assigned_to);
CREATE INDEX idx_deliverables_status ON deliverables(status);

-- Deliverable Versions
CREATE INDEX idx_deliverable_versions_deliverable_id ON deliverable_versions(deliverable_id);

-- Comments
CREATE INDEX idx_comments_task_id ON comments(task_id);
CREATE INDEX idx_comments_project_id ON comments(project_id);
CREATE INDEX idx_comments_deliverable_id ON comments(deliverable_id);
CREATE INDEX idx_comments_user_id ON comments(user_id);
CREATE INDEX idx_comments_parent_id ON comments(parent_id);
CREATE INDEX idx_comments_created_at ON comments(created_at);

-- Notifications
CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_read ON notifications(read);
CREATE INDEX idx_notifications_created_at ON notifications(created_at);

-- Activity Log
CREATE INDEX idx_activity_log_project_id ON activity_log(project_id);
CREATE INDEX idx_activity_log_user_id ON activity_log(user_id);
CREATE INDEX idx_activity_log_timestamp ON activity_log(timestamp);

-- =============================================================================
-- Trigger for updated_at timestamps
-- =============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply trigger to tables with updated_at column
CREATE TRIGGER update_projects_updated_at BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_briefs_updated_at BEFORE UPDATE ON briefs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =============================================================================
-- Schema Version Tracking
-- =============================================================================
CREATE TABLE schema_version (
    version VARCHAR(20) PRIMARY KEY,
    applied_at TIMESTAMP NOT NULL DEFAULT NOW(),
    description TEXT
);


-- =============================================================================
-- Complete
-- =============================================================================
