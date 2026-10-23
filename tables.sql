create database if not exists corporate_file_portal;
use corporate_file_portal;

-- 1. corporate departments
create table departments (
    department_id int auto_increment primary key,
    department_name varchar(100) not null unique,
    parent_department_id int null,

    constraint fk_department_parent
        foreign key (parent_department_id)
        references departments(department_id)
        on delete set null
);

-- 2. roles
create table roles (
    role_id int auto_increment primary key,
    role_name varchar(50) not null unique
);

-- 3. employees
create table users (
    user_id int auto_increment primary key,
    full_name varchar(100) not null,
    email varchar(150) not null unique,
    password_hash varchar(255) not null,
    department_id int not null,
    status enum('active', 'inactive') not null default 'active',
    clearance_level tinyint not null default 1,
    created_at timestamp default current_timestamp,

    constraint chk_clearance
        check (clearance_level between 1 and 3),

    constraint fk_user_department
        foreign key (department_id)
        references departments(department_id)
);

-- a user can have multiple roles
create table user_roles (
    user_id int not null,
    role_id int not null,
    primary key (user_id, role_id),

    foreign key (user_id) references users(user_id),
    foreign key (role_id) references roles(role_id)
);

-- 4. files and their metadata
create table files (
    file_id int auto_increment primary key,
    filename varchar(255) not null,
    owner_id int not null,
    department_id int not null,
    classification_level tinyint not null default 1,
    storage_path varchar(500) not null,
    checksum char(64) null,
    created_at timestamp default current_timestamp,

    constraint chk_file_classification
        check (classification_level between 1 and 3),

    foreign key (owner_id) references users(user_id),
    foreign key (department_id) references departments(department_id),

    index idx_files_department (department_id),
    index idx_files_owner (owner_id)
);

-- 5. dac: permissions granted by file owners
create table file_permissions (
    permission_id int auto_increment primary key,
    file_id int not null,
    grantee_user_id int not null,
    permission_type enum('view', 'download', 'edit', 'share')
        not null,
    granted_by int not null,
    granted_at timestamp default current_timestamp,
    expires_at timestamp null,

    unique (file_id, grantee_user_id, permission_type),

    foreign key (file_id) references files(file_id)
        on delete cascade,
    foreign key (grantee_user_id) references users(user_id),
    foreign key (granted_by) references users(user_id),

    index idx_permission_grantee (grantee_user_id, file_id)
);

-- 6. mac: organization-controlled department restrictions
create table department_policies (
    policy_id int auto_increment primary key,
    file_department_id int not null,
    blocked_department_id int not null,
    reason varchar(255) not null,
    created_at timestamp default current_timestamp,

    unique (file_department_id, blocked_department_id),

    foreign key (file_department_id)
        references departments(department_id),
    foreign key (blocked_department_id)
        references departments(department_id),

    constraint chk_different_departments
        check (file_department_id <> blocked_department_id)
);

-- 7. file version history
create table file_versions (
    version_id int auto_increment primary key,
    file_id int not null,
    version_number int not null,
    storage_path varchar(500) not null,
    checksum char(64) null,
    uploaded_by int not null,
    uploaded_at timestamp default current_timestamp,

    unique (file_id, version_number),

    foreign key (file_id) references files(file_id)
        on delete cascade,
    foreign key (uploaded_by) references users(user_id)
);

-- 8. security audit trail
create table audit_logs (
    log_id bigint auto_increment primary key,
    actor_id int null,
    file_id int null,
    action varchar(50) not null,
    result enum('success', 'denied', 'failure') not null,
    details varchar(500),
    created_at timestamp default current_timestamp,

    foreign key (actor_id) references users(user_id)
        on delete set null,
    foreign key (file_id) references files(file_id)
        on delete set null,

    index idx_audit_time (created_at),
    index idx_audit_actor (actor_id, created_at)
);