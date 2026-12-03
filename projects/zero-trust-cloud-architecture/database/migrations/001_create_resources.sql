CREATE TABLE IF NOT EXISTS resources (
    resource_id text PRIMARY KEY,
    department text NOT NULL CHECK (department IN ('Finance', 'Engineering', 'Human Resources', 'Legal')),
    classification text NOT NULL CHECK (classification IN ('internal', 'confidential')),
    title text NOT NULL,
    summary text NOT NULL
);
