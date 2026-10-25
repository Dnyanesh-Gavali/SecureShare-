document.addEventListener("DOMContentLoaded", () => {

    // --- CUSTOM POP-UP (TOAST) FUNCTION ---
    function showToast(message, isError = false) {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = `toast ${isError ? 'error' : 'success'}`;
        toast.innerText = message;
        container.appendChild(toast);

        // Animate in
        setTimeout(() => toast.classList.add('show'), 10);
        // Animate out and remove
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // 1. AUTHENTICATION PAGES (Login & Register)

    const registerForm = document.getElementById('register-form');
    if (registerForm) {
        registerForm.addEventListener('submit', (e) => {
            e.preventDefault();

            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;
            const name = document.getElementById('fullname').value;
            const department = document.getElementById('department').options[document.getElementById('department').selectedIndex].text;

            const newUser = { name, email, password, department, role: "Employee" };
            let users = JSON.parse(localStorage.getItem('secureShareUsers')) || [];

            if (users.some(user => user.email === email)) {
                showToast("Email is already registered!", true); // Red error toast
                return;
            }

            users.push(newUser);
            localStorage.setItem('secureShareUsers', JSON.stringify(users));

            showToast("Account registered! Redirecting...", false); // Green success toast
            setTimeout(() => window.location.href = 'login.html', 1500); // Delay so user reads toast
        });
    }


    const loginForm = document.getElementById('login-form');

    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const email = document.getElementById('email').value.trim();
            const password = document.getElementById('password').value;

            try {
                const response = await fetch('http://127.0.0.1:5000/api/login', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    credentials: 'include',
                    body: JSON.stringify({ email, password })
                });

                const data = await response.json();

                if (response.ok) {
                    localStorage.setItem('currentUser', JSON.stringify({
                        name: data.user.full_name,
                        email: data.user.email,
                        department: data.user.department_id,
                        user_id: data.user.user_id
                    }));

                    window.location.href = './dashboard';
                } else {
                    showToast(data.message || 'Login failed', true);
                }
            } catch (error) {
                showToast('Cannot connect to Flask. Make sure app.py is running.', true);
            }
        });
    }

    // DASHBOARD PAGE (Index)

    const tableBody = document.getElementById('file-table-body');
    if (tableBody) {
        // Populate Metrics
        document.getElementById('metric-files').textContent = mockData.stats.totalFiles;
        document.getElementById('metric-users').textContent = mockData.stats.activeUsers;
        document.getElementById('metric-perms').textContent = mockData.stats.permissionsGranted;

        // Retrieve the logged-in user from localStorage, fallback to mockData if directly opening page
        const activeUser = JSON.parse(localStorage.getItem('currentUser')) || mockData.currentUser;

        // Populate User Profile & Logout Button
        const userContainer = document.getElementById('current-user-display');
        if (userContainer) {
            userContainer.innerHTML = `
                <div style="margin-top: auto; border-top: 1px solid var(--border-color); padding-top: 1rem;">
                    <p style="font-weight: 600; color: var(--text-primary);">${activeUser.name || 'Admin User'}</p>
                    <p style="color: var(--text-secondary); font-size: 0.8rem; margin-bottom: 15px;">${activeUser.department || 'Admin'} | ${activeUser.email}</p>
                    <button id="logout-btn" style="background-color: rgba(255, 59, 48, 0.1); color: var(--tag-high); border: none; padding: 0.6rem; border-radius: 8px; font-weight: 600; width: 100%; cursor: pointer; transition: background 0.2s;">
                        Sign Out
                    </button>
                </div>
            `;
            // Attach event listener to the logout button
            document.getElementById('logout-btn').addEventListener('click', async () => {
                try {
                    await fetch('/api/logout', {
                        method: 'POST',
                        credentials: 'same-origin'
                    });
                } finally {
                    localStorage.removeItem('currentUser');
                    window.location.href = '/login';
                }
            });
        }

        // Render File Table
        mockData.files.forEach(file => {
            const row = document.createElement('tr');
            row.dataset.fileId = file.file_id;

            // Determine tag class based on classification
            const tagClass = file.classification.toLowerCase();

            row.innerHTML = `
                <td style="font-weight: 500;">📄 ${file.filename}</td>
                <td>${file.department}</td>
                <td><span class="tag ${tagClass}">${file.classification}</span></td>
                <td><span class="tag ${tagClass}">${file.clearance}</span></td>
                <td style="color: var(--text-secondary);">${file.owner}</td>
                <td>
                    <button style="background:var(--accent-blue); border:none; color:white; padding: 6px 12px; border-radius: 6px; font-weight: 500; cursor:pointer; margin-right: 8px; box-shadow: 0 2px 5px rgba(0,122,255,0.3);">Download</button>
                    <button style="background:transparent; border:1px solid var(--accent-blue); color:var(--accent-blue); padding: 5px 11px; border-radius: 6px; font-weight: 500; cursor:pointer;">Share</button>
                </td>
            `;
            tableBody.appendChild(row);
        });
    }

    // 4. Render Departments Grid
    const deptGrid = document.getElementById('departments-grid');
    if (deptGrid && mockData.departments) {
        mockData.departments.forEach(dept => {
            deptGrid.innerHTML += `
                    <div class="metric-card">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                            <h3 style="margin: 0; font-size: 1.5rem;">${dept.name}</h3>
                            <span class="tag low">${dept.status}</span>
                        </div>
                        <p style="color: var(--text-primary); margin-bottom: 0.5rem;"><strong>Head:</strong> ${dept.head}</p>
                        <p style="color: var(--text-primary); margin-bottom: 0.5rem;"><strong>Active Users:</strong> ${dept.users}</p>
                        <p style="color: var(--tag-high); font-size: 0.85rem; font-weight: 500; margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--border-color);">
                            🔒 MAC: ${dept.mac_policy}
                        </p>
                    </div>
                `;
        });
    }

    // 5. Render Audit Logs Table
    const auditBody = document.getElementById('audit-table-body');
    if (auditBody && mockData.auditLogs) {
        mockData.auditLogs.forEach(log => {
            const resultClass = log.result === "Success" ? "low" : "high"; // low = Green, high = Red in our CSS

            auditBody.innerHTML += `
                    <tr>
                        <td style="color: var(--text-secondary);">#${log.log_id}</td>
                        <td>${log.time}</td>
                        <td style="font-weight: 500;">${log.actor}</td>
                        <td>${log.action}</td>
                        <td><span class="tag ${resultClass}">${log.result}</span></td>
                    </tr>
                `;
        });
    }



    const macNav = document.createElement('li');
    macNav.innerHTML = '<a href="#" data-target="mac-policies-section">MAC Policies</a>';
    document.getElementById('sidebar-nav')?.appendChild(macNav);

    const macSection = document.createElement('section');
    macSection.id = 'mac-policies-section';
    macSection.className = 'view-section';
    macSection.innerHTML = `
    <h1>MAC Policy Management</h1>
    <p style="color:var(--text-secondary);margin-bottom:24px">
        Create and remove mandatory department access restrictions.
    </p>

    <div class="metric-card" style="margin-bottom:24px">
        <h3>Create MAC Policy</h3>
        <form id="mac-policy-form">
            <label for="mac-file-dept">Department owning the files</label>
            <select id="mac-file-dept" required>
                <option value="4">HR</option>
                <option value="5">Engineering</option>
                <option value="6">Finance</option>
            </select>

            <label for="mac-blocked-dept" style="display:block;margin-top:16px">
                Department to block
            </label>
            <select id="mac-blocked-dept" required>
                <option value="5">Engineering</option>
                <option value="4">HR</option>
                <option value="6">Finance</option>
            </select>

            <label for="mac-reason" style="display:block;margin-top:16px">
                Reason
            </label>
            <input id="mac-reason" type="text" maxlength="500"
                   placeholder="Enter the policy reason" required
                   style="width:100%;margin:8px 0 16px;padding:12px">

            <button type="submit" class="btn-primary">Create Policy</button>
        </form>
    </div>

    <div class="metric-card">
        <h3>Existing MAC Policies</h3>
        <p id="mac-policy-message">Loading policies...</p>
        <div style="overflow-x:auto">
            <table style="width:100%;border-collapse:collapse">
                <thead>
                    <tr>
                        <th>File Department</th>
                        <th>Blocked Department</th>
                        <th>Reason</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody id="mac-policy-table"></tbody>
            </table>
        </div>
    </div>
`;
    document.querySelector('main')?.appendChild(macSection);

    const macPolicyTable = document.getElementById('mac-policy-table');
    const macPolicyMessage = document.getElementById('mac-policy-message');

    async function loadMacPolicies() {
        macPolicyMessage.textContent = 'Loading policies...';

        try {
            const response = await fetch('/api/mac/policies', {
                credentials: 'same-origin'
            });
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || 'Unable to load policies');
            }

            macPolicyTable.replaceChildren();

            if (data.policies.length === 0) {
                macPolicyMessage.textContent = 'No MAC policies created yet.';
                return;
            }

            macPolicyMessage.textContent = '';

            data.policies.forEach(policy => {
                const row = document.createElement('tr');

                for (const value of [
                    policy.file_department,
                    policy.blocked_department,
                    policy.reason
                ]) {
                    const cell = document.createElement('td');
                    cell.textContent = value;
                    cell.style.padding = '12px';
                    row.appendChild(cell);
                }

                const actionCell = document.createElement('td');
                const deleteButton = document.createElement('button');
                deleteButton.textContent = 'Delete';
                deleteButton.type = 'button';
                deleteButton.addEventListener('click', async () => {
                    if (!confirm('Delete this MAC policy?')) return;

                    try {
                        const result = await fetch(
                            `/api/mac/policies/${policy.policy_id}`,
                            {
                                method: 'DELETE',
                                credentials: 'same-origin'
                            }
                        );
                        const resultData = await result.json();

                        if (!result.ok) {
                            throw new Error(resultData.message || 'Delete failed');
                        }

                        showToast('MAC policy deleted');
                        await loadMacPolicies();
                    } catch (error) {
                        showToast(error.message, true);
                    }
                });

                actionCell.appendChild(deleteButton);
                row.appendChild(actionCell);
                macPolicyTable.appendChild(row);
            });
        } catch (error) {
            macPolicyMessage.textContent = error.message;
        }
    }

    document.getElementById('mac-policy-form').addEventListener('submit', async event => {
        event.preventDefault();

        const fileDepartment = document.getElementById('mac-file-dept').value;
        const blockedDepartment = document.getElementById('mac-blocked-dept').value;
        const reason = document.getElementById('mac-reason').value.trim();

        if (fileDepartment === blockedDepartment) {
            showToast('A department cannot block itself', true);
            return;
        }

        try {
            const response = await fetch('/api/mac/policies', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({
                    file_department_id: Number(fileDepartment),
                    blocked_department_id: Number(blockedDepartment),
                    reason
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || 'Could not create policy');
            }

            showToast('MAC policy created successfully');
            event.target.reset();
            await loadMacPolicies();
        } catch (error) {
            showToast(error.message, true);
        }
    });


    // 3. SPA ROUTING (Sidebar Navigation)
    const nav = document.getElementById('sidebar-nav');

    function showSection(targetId, clickedLink) {
        const targetSection = document.getElementById(targetId);

        if (!targetSection) {
            console.error(`Section not found: ${targetId}`);
            return;
        }

        // Hide every view and remove its active state
        document.querySelectorAll('.view-section').forEach(section => {
            section.classList.remove('active');
            section.style.display = 'none';
        });

        // Show the selected view
        targetSection.classList.add('active');
        targetSection.style.display = 'block';

        // Update sidebar highlighting
        nav.querySelectorAll('li').forEach(item => {
            item.classList.remove('active');
        });

        if (clickedLink) {
            clickedLink.closest('li')?.classList.add('active');
        }
    }

    // Use event delegation so dynamically added navigation links work too
    nav?.addEventListener('click', event => {
        const link = event.target.closest('a[data-target]');

        if (!link || !nav.contains(link)) return;

        event.preventDefault();
        showSection(link.dataset.target, link);

        // Load MAC policies only when that page is opened
        if (link.dataset.target === 'mac-policies-section') {
            if (typeof loadMacPolicies === 'function') {
                loadMacPolicies();
            }
        }
    });

    // Ensure the dashboard is visible initially
    showSection('view-dashboard', nav?.querySelector(
        'a[data-target="view-dashboard"]'
    ));


    // ==========================================
    // 6. MODAL HANDLING (Upload & Share)
    // ==========================================
    const uploadModal = document.getElementById('upload-modal');
    const shareModal = document.getElementById('share-modal');

    // Open Upload Modal
    const uploadBtn = document.getElementById('upload-btn');
    if (uploadBtn) {
        uploadBtn.addEventListener('click', () => {
            uploadModal.classList.add('active');
        });
    }

    // Open Share Modal (Event delegation for dynamically generated buttons)

    // Open Share Modal and handle secure downloads
    if (tableBody) {
        tableBody.addEventListener('click', async (e) => {
            const button = e.target.closest('button');
            if (!button) return;

            const row = button.closest('tr');
            if (!row) return;

            if (button.innerText.trim() === 'Share') {
                shareModal.classList.add('active');
                return;
            }


            if (button.innerText.trim() === 'Download') {
                const fileId = row.dataset.fileId;

                if (!fileId) {
                    showToast('File ID is missing from this row.', true);
                    return;
                }

                try {
                    const response = await fetch(
                        `/api/files/${fileId}/download`,
                        { credentials: 'same-origin' }
                    );

                    if (!response.ok) {
                        const error = await response.json();
                        throw new Error(error.message || 'Download failed');
                    }

                    const blob = await response.blob();
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement('a');

                    link.href = url;
                    link.download = row.querySelector('td')?.textContent
                        .replace('📄', '').trim() || 'download';

                    document.body.appendChild(link);
                    link.click();
                    link.remove();
                    URL.revokeObjectURL(url);

                    showToast('File downloaded successfully.');
                } catch (error) {
                    showToast(error.message, true);
                }
            }

        });
    }


    // Close Modals
    document.getElementById('close-upload')?.addEventListener('click', () => uploadModal.classList.remove('active'));
    document.getElementById('close-share')?.addEventListener('click', () => shareModal.classList.remove('active'));

    // Close Modals if clicking outside the card
    window.addEventListener('click', (e) => {
        if (e.target === uploadModal) uploadModal.classList.remove('active');
        if (e.target === shareModal) shareModal.classList.remove('active');
    });

    // Handle Upload Submission
    const uploadForm = document.getElementById('upload-form');
    if (uploadForm) {
        uploadForm.addEventListener('submit', (e) => {
            e.preventDefault();
            // In reality, this would use fetch() with FormData
            showToast("File encrypted and uploaded successfully!", false);
            uploadModal.classList.remove('active');
            uploadForm.reset();
        });
    }

    // Handle Share Submission
    const shareForm = document.getElementById('share-form');
    if (shareForm) {
        shareForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const grantee = document.getElementById('share-email').value;
            // In reality, this would send a POST request to update the file_permissions table
            showToast(`Access granted to ${grantee}`, false);
            shareModal.classList.remove('active');
            shareForm.reset();
        });
    }
});