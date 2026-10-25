-- use corporate_file_portal;

-- start transaction;

-- -- 1. departments
-- insert into departments (department_name)
-- values
--     ('hr'),
--     ('engineering'),
--     ('finance');

-- -- 2. roles
-- insert into roles (role_name)
-- values
--     ('admin'),
--     ('employee'),
--     ('manager');

-- -- 3. users
-- -- temporary hashes: replace before enabling login.
-- insert into users
--     (full_name, email, password_hash, department_id, status, clearance_level)
-- values
--     ('aarav sharma', 'aarav@company.com', 'temp_hash_1',
--         (select department_id from departments where department_name = 'hr'),
--         'active', 3),

--     ('diya patel', 'diya@company.com', 'temp_hash_2',
--         (select department_id from departments where department_name = 'engineering'),
--         'active', 2),

--     ('rohan mehta', 'rohan@company.com', 'temp_hash_3',
--         (select department_id from departments where department_name = 'finance'),
--         'active', 2),

--     ('admin user', 'admin@company.com', 'temp_hash_4',
--         (select department_id from departments where department_name = 'hr'),
--         'active', 3);

-- -- 4. assign roles
-- insert into user_roles (user_id, role_id)
-- select u.user_id, r.role_id
-- from users u
-- join roles r on
--     (u.email <> 'admin@company.com' and r.role_name = 'employee')
--     or
--     (u.email = 'admin@company.com' and r.role_name = 'admin')
-- where u.email in (
--     'aarav@company.com',
--     'diya@company.com',
--     'rohan@company.com',
--     'admin@company.com'
-- );

-- -- 5. file metadata (actual encrypted files will be added later)
-- insert into files
--     (filename, owner_id, department_id, classification_level,
--      storage_path, checksum)
-- values
--     ('salary_report.pdf',
--         (select user_id from users where email = 'aarav@company.com'),
--         (select department_id from departments where department_name = 'hr'),
--         3, 'pending/salary_report.pdf', null),

--     ('project_report.pdf',
--         (select user_id from users where email = 'diya@company.com'),
--         (select department_id from departments where department_name = 'engineering'),
--         2, 'pending/project_report.pdf', null);

-- -- 6. mac policy: hr files are blocked from engineering
-- insert into department_policies
--     (file_department_id, blocked_department_id, reason)
-- values
--     (
--         (select department_id from departments where department_name = 'hr'),
--         (select department_id from departments where department_name = 'engineering'),
--         'hr confidential files cannot be accessed by engineering'
--     );

-- -- 7. dac: rohan can view the project report
-- insert into file_permissions
--     (file_id, grantee_user_id, permission_type, granted_by)
-- values
--     (
--         (select file_id from files where filename = 'project_report.pdf'),
--         (select user_id from users where email = 'rohan@company.com'),
--         'view',
--         (select user_id from users where email = 'diya@company.com')
--     );

-- -- 8. initial file versions
-- insert into file_versions
--     (file_id, version_number, storage_path, checksum, uploaded_by)
-- values
--     (
--         (select file_id from files where filename = 'salary_report.pdf'),
--         1, 'pending/salary_report.pdf', null,
--         (select user_id from users where email = 'aarav@company.com')
--     ),
--     (
--         (select file_id from files where filename = 'project_report.pdf'),
--         1, 'pending/project_report.pdf', null,
--         (select user_id from users where email = 'diya@company.com')
--     );

-- commit;


-- Testing
use corporate_file_portal;

-- SELECT
--     u.user_id,
--     u.full_name,
--     u.email,
--     d.department_name,
--     u.clearance_level
-- FROM users u
-- JOIN departments d
--     ON u.department_id = d.department_id;

-- SELECT
--     f.file_id,
--     f.filename,
--     d.department_name,
--     f.classification_level
-- FROM files f
-- JOIN departments d
--     ON f.department_id = d.department_id;

select * from users;